#!/usr/bin/env python3
"""Regente: ferramenta de apoio da skill (perfis, runs, lotes, deduplicação e relatório).

Só biblioteca padrão. Não chama modelos, não acessa a rede, não executa nada que veio de um modelo:
lê e escreve JSON/Markdown dentro de `.regente/runs/<id>/` e consulta o git em modo leitura.

Uso:
  regente.py perfis [NOME]
  regente.py modos
  regente.py misto --sessao opus:high --implementador sonnet:medium [--revisor M:E] [--testador M:E]
                   [--varredor M:E] [--verificador M:E] [--testadores N] [--paralelo N]
  regente.py iniciar --modo MODO --perfil PERFIL [--pedido TEXTO]
  regente.py lotes ID [--max-kb 120] [--caminho PASTA ...]
  regente.py juntar ID
  regente.py relatorio ID
  regente.py intocado ID
  regente.py aprovar ID ACHADO [ACHADO ...]
"""
import argparse
import datetime as dt
import fnmatch
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
PERFIS = json.loads((AQUI / "perfis.json").read_text(encoding="utf-8"))
ARQ_MISTO = Path(os.environ.get("REGENTE_CONFIG", Path.home() / ".config" / "regente")) / "misto.json"
MODELOS = ("haiku", "sonnet", "opus", "fable")
EFFORTS = ("low", "medium", "high", "xhigh", "max")
GRAVIDADES = ("critica", "alta", "media", "baixa")
MODOS_VARREDURA = {}  # preenchido por carregar_modos()

IGNORAR_DIRS = {".git", ".regente", "node_modules", "vendor", "dist", "build", ".next", "__pycache__",
                ".venv", "venv", "env", ".mypy_cache", ".pytest_cache", "coverage", ".turbo", ".cache",
                "Pods", "DerivedData", "target", ".idea", ".vscode"}
BLOQUEIO = [".env*", "*.pem", "*.key", "*.p12", "*credentials*", "*secret*", "*.sqlite", "*.db", "*.dump",
            "*.log", "*.lock", "package-lock.json", "yarn.lock", "pnpm-lock.yaml", "*.min.js", "*.map"]
EXT_CODIGO = {".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".vue", ".svelte", ".go", ".rs", ".java",
              ".kt", ".swift", ".rb", ".php", ".cs", ".c", ".h", ".cpp", ".hpp", ".sh", ".sql", ".html",
              ".css", ".scss", ".json", ".yml", ".yaml", ".toml", ".ini", ".cfg", ".asm", ".nasm", ".m"}


def sair(msg: str):
    sys.exit(f"regente: {msg}")


# ------------------------------------------------------------------ modos e perfis
def carregar_modos() -> dict:
    modos = {}
    for arq in sorted((AQUI / "modos").glob("*.md")):
        meta = {}
        texto = arq.read_text(encoding="utf-8")
        m = re.match(r"---\n(.*?)\n---\n", texto, re.S)
        if m:
            for linha in m.group(1).splitlines():
                if ":" in linha:
                    k, v = linha.split(":", 1)
                    meta[k.strip()] = v.strip()
        meta["arquivo"] = str(arq)
        modos[arq.stem] = meta
    for nome, meta in modos.items():
        if meta.get("tipo") == "varredura":
            MODOS_VARREDURA[nome] = meta.get("prefixo", nome[:3].upper())
    return modos


MODOS = carregar_modos()


def perfil(nome: str) -> dict:
    perfis = PERFIS["perfis"]
    if nome.isdigit():
        nome = next((k for k, v in perfis.items() if str(v["numero"]) == nome), nome)
    if nome not in perfis:
        sair(f"perfil desconhecido: {nome}. Opções: {', '.join(perfis)}")
    p = json.loads(json.dumps(perfis[nome]))
    if nome == "misto" and ARQ_MISTO.exists():
        p.update(json.loads(ARQ_MISTO.read_text(encoding="utf-8")))
        p["resumo"] = "Seu perfil personalizado (regente.py misto)."
    p["id"] = nome
    return p


def aplicar_piso(p: dict, modo: str) -> list:
    """Sobe o modelo de um papel quando o bench mostrou que o modelo do perfil não basta naquele modo."""
    avisos = []
    for papel, minimo in PERFIS.get("piso_por_modo", {}).get(modo, {}).items():
        v = p.get(papel)
        if isinstance(v, dict) and MODELOS.index(v["modelo"]) < MODELOS.index(minimo):
            avisos.append(f"{papel} {v['modelo']} → {minimo} no modo {modo} (medido no bench)")
            p[papel] = {**v, "modelo": minimo}
    return avisos


def fmt_papel(v) -> str:
    if v == "sessao":
        return "a própria sessão"
    extra = f" ×{v['quantos']}" if v.get("quantos", 1) > 1 else ""
    return f"{v['modelo']}/{v['effort']}{extra}"


def cmd_perfis(a):
    if a.nome:
        p = perfil(a.nome)
        print(f"{p['numero']}. {p['nome']} ({p['id']}) — {p['resumo']}")
        for papel in PERFIS["papeis"]:
            print(f"  {papel:<14} {fmt_papel(p[papel])}")
        print(f"  {'paralelo_max':<14} {p['paralelo_max']}")
        return
    for nome in PERFIS["perfis"]:
        p = perfil(nome)
        marca = "  (padrão)" if nome == PERFIS["padrao"] else ""
        print(f"{p['numero']}. {p['nome']:<16} {p['id']:<16} sessão {fmt_papel(p['sessao']):<14} "
              f"impl {fmt_papel(p['implementador']):<16} rev {fmt_papel(p['revisor']):<12}{marca}")


def cmd_modos(a):
    for nome, meta in MODOS.items():
        beta = " (beta)" if meta.get("estado") == "beta" else ""
        print(f"{nome:<14} {meta.get('tipo', '?'):<13} {meta.get('prefixo', ''):<4} {meta.get('foco', '')}{beta}")


def papel_arg(texto: str) -> dict:
    try:
        modelo, effort = texto.split(":")
    except ValueError:
        raise argparse.ArgumentTypeError("use MODELO:EFFORT, ex.: opus:high")
    if modelo not in MODELOS or effort not in EFFORTS:
        raise argparse.ArgumentTypeError(f"modelo em {MODELOS}, effort em {EFFORTS}")
    return {"modelo": modelo, "effort": effort}


def cmd_misto(a):
    atual = json.loads(ARQ_MISTO.read_text(encoding="utf-8")) if ARQ_MISTO.exists() else {}
    for papel in ("sessao", "implementador", "revisor", "testador", "varredor", "verificador"):
        v = getattr(a, papel)
        if v:
            atual[papel] = v
    if a.implementador_sessao:
        atual["implementador"] = "sessao"
    if a.testadores:
        base = atual.get("testador") or PERFIS["perfis"]["misto"]["testador"]
        atual["testador"] = {**base, "quantos": a.testadores}
    if a.paralelo:
        atual["paralelo_max"] = a.paralelo
    ARQ_MISTO.parent.mkdir(parents=True, exist_ok=True)
    ARQ_MISTO.write_text(json.dumps(atual, indent=2, ensure_ascii=False), encoding="utf-8")
    cmd_perfis(argparse.Namespace(nome="misto"))


# ------------------------------------------------------------------ git (só leitura)
def git(*args, cwd=None) -> str:
    try:
        r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return r.stdout if r.returncode == 0 else ""


def foto_git(raiz: Path) -> dict:
    status = git("status", "--porcelain", "--untracked-files=all", cwd=raiz)
    linhas = sorted(l for l in status.splitlines() if ".regente/" not in l)
    diff = git("diff", "HEAD", "--", ".", ":(exclude).regente", cwd=raiz)
    sujos = {}
    for l in linhas:
        caminho = l[3:].split(" -> ")[-1].strip('"')
        arq = raiz / caminho
        if arq.is_file():
            sujos[caminho] = hashlib.sha256(arq.read_bytes()).hexdigest()[:16]
    return {"head": git("rev-parse", "HEAD", cwd=raiz).strip(), "status": linhas,
            "diff_sha": hashlib.sha256(diff.encode()).hexdigest()[:16], "arquivos": sujos}


# ------------------------------------------------------------------ runs
def raiz_projeto() -> Path:
    top = git("rev-parse", "--show-toplevel").strip()
    return Path(top) if top else Path.cwd()


def pasta_run(rid: str) -> Path:
    p = raiz_projeto() / ".regente" / "runs" / rid
    if not (p / "run.json").exists():
        sair(f"run não encontrado: {p}")
    return p


def ler_run(rid: str) -> dict:
    return json.loads((pasta_run(rid) / "run.json").read_text(encoding="utf-8"))


def proteger_regente(raiz: Path):
    """Mantém .regente/ fora do git sem mexer no .gitignore do projeto."""
    excl = raiz / ".git" / "info" / "exclude"
    if excl.parent.is_dir():
        atual = excl.read_text(encoding="utf-8") if excl.exists() else ""
        if ".regente/" not in atual.split():
            excl.write_text(atual + ("\n" if atual and not atual.endswith("\n") else "") + ".regente/\n",
                            encoding="utf-8")


def cmd_iniciar(a):
    if a.modo not in MODOS:
        sair(f"modo desconhecido: {a.modo}. Opções: {', '.join(MODOS)}")
    p = perfil(a.perfil or PERFIS["padrao"])
    avisos = aplicar_piso(p, a.modo)
    raiz = raiz_projeto()
    proteger_regente(raiz)
    rid = dt.datetime.now().strftime("%Y%m%d-%H%M%S") + f"-{a.modo[:3]}"
    pasta = raiz / ".regente" / "runs" / rid
    pasta.mkdir(parents=True, exist_ok=False)
    run = {"id": rid, "modo": a.modo, "tipo": MODOS[a.modo].get("tipo"), "perfil": p,
           "pedido": a.pedido or "", "raiz": str(raiz), "inicio": dt.datetime.now().isoformat(timespec="seconds"),
           "git": foto_git(raiz)}
    (pasta / "run.json").write_text(json.dumps(run, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"RUN: {rid}")
    print(f"PASTA: {pasta}")
    print(f"MODO: {a.modo} ({MODOS[a.modo].get('tipo')}) — arquivo do modo: {MODOS[a.modo]['arquivo']}")
    print(f"PERFIL: {p['numero']}. {p['nome']} — {p['resumo']}")
    for papel in PERFIS["papeis"]:
        print(f"  {papel:<14} {fmt_papel(p[papel])}")
    print(f"  {'paralelo_max':<14} {p['paralelo_max']}")
    if p.get("fluxo") == "revezamento" and run["tipo"] == "implementacao":
        print("FLUXO: revezamento — a sessão não lê código: siga a seção 'Fluxo revezamento' do SKILL.md.")
    for av in avisos:
        print(f"PISO: {av}")
    if run["git"]["status"]:
        print(f"AVISO: {len(run['git']['status'])} arquivo(s) já modificados antes do run (ficam registrados).")


# ------------------------------------------------------------------ lotes
def bloqueado(caminho: str) -> bool:
    partes = Path(caminho).parts
    return any(fnmatch.fnmatch(p.lower(), pad) for p in partes for pad in BLOQUEIO)


def listar_arquivos(raiz: Path, caminhos: list) -> list:
    saida = git("ls-files", "--cached", "--others", "--exclude-standard", cwd=raiz)
    if saida:
        todos = saida.splitlines()
    else:
        todos = []
        for d, subdirs, arqs in os.walk(raiz):
            subdirs[:] = [s for s in subdirs if s not in IGNORAR_DIRS]
            todos += [str((Path(d) / f).relative_to(raiz)) for f in arqs]
    filtro = [c.rstrip("/") for c in caminhos or []]
    res = []
    for c in todos:
        if filtro and not any(c == f or c.startswith(f + "/") for f in filtro):
            continue
        if any(p in IGNORAR_DIRS for p in Path(c).parts) or bloqueado(c):
            continue
        if Path(c).suffix.lower() not in EXT_CODIGO:
            continue
        arq = raiz / c
        if arq.is_file() and 0 < arq.stat().st_size <= 400_000:
            res.append((c, arq.stat().st_size))
    return sorted(res)


def cmd_lotes(a):
    pasta = pasta_run(a.id)
    run = ler_run(a.id)
    raiz = Path(run["raiz"])
    arquivos = listar_arquivos(raiz, a.caminho)
    if not arquivos:
        sair("nenhum arquivo de código encontrado")
    if a.max_kb is None:  # sem --max-kb: o perfil pode fixar o tamanho do lote (lote_kb); senão, 120
        a.max_kb = int(run["perfil"].get("lote_kb", 120))
    limite = a.max_kb * 1024
    lotes, atual, tam = [], [], 0
    for c, t in arquivos:  # ordem alfabética mantém pastas juntas
        if atual and tam + t > limite:
            lotes.append(atual)
            atual, tam = [], 0
        atual.append(c)
        tam += t
    if atual:
        lotes.append(atual)
    dados = [{"lote": i + 1, "arquivos": l, "kb": round(sum(dict(arquivos)[c] for c in l) / 1024)}
             for i, l in enumerate(lotes)]
    (pasta / "lotes.json").write_text(json.dumps(dados, indent=2, ensure_ascii=False), encoding="utf-8")
    total = sum(t for _, t in arquivos)
    print(f"{len(arquivos)} arquivos, {round(total / 1024)} KB, {len(lotes)} lote(s) de até {a.max_kb} KB")
    for d in dados:
        print(f"  lote {d['lote']}: {len(d['arquivos'])} arquivos, {d['kb']} KB "
              f"({d['arquivos'][0]} … {d['arquivos'][-1]}) → candidatos-{d['lote']}.jsonl")
    print(f"LOTES: {pasta / 'lotes.json'}")


# ------------------------------------------------------------------ juntar e deduplicar
CAMPOS = ("arquivo", "linha", "modo", "gravidade", "titulo", "porque", "evidencia", "sugestao")


def ler_jsonl(arq: Path) -> tuple:
    itens, ruins = [], 0
    for linha in arq.read_text(encoding="utf-8", errors="replace").splitlines():
        linha = linha.strip().rstrip(",")
        if not linha or linha in ("[", "]"):
            continue
        try:
            obj = json.loads(linha)
        except json.JSONDecodeError:
            ruins += 1
            continue
        if isinstance(obj, list):
            itens += [o for o in obj if isinstance(o, dict)]
        elif isinstance(obj, dict):
            itens.append(obj)
    return itens, ruins


def normaliza_achado(c: dict, modo_run: str):
    if any(not str(c.get(k, "")).strip() for k in CAMPOS):
        return None
    try:
        c["linha"] = int(c["linha"])
        c["linha_fim"] = max(int(c.get("linha_fim") or c["linha"]), c["linha"])
    except (TypeError, ValueError):
        return None
    c["arquivo"] = str(c["arquivo"]).lstrip("./")
    c["gravidade"] = str(c["gravidade"]).lower().replace("í", "i").replace("é", "e")
    if c["gravidade"] not in GRAVIDADES:
        c["gravidade"] = "media"
    modo = str(c["modo"]).lower().replace("ç", "c").replace("ã", "a")
    c["modo"] = modo if modo in MODOS_VARREDURA else modo_run
    c.setdefault("confianca", "media")
    c.setdefault("categoria", "")
    return c


def palavras(t: str) -> set:
    return {w for w in re.findall(r"\w{4,}", t.lower())}


def mesmo_problema(a: dict, b: dict) -> bool:
    if a["arquivo"] != b["arquivo"] or a["modo"] != b["modo"]:
        return False
    perto = a["linha"] <= b["linha_fim"] + 3 and b["linha"] <= a["linha_fim"] + 3
    if not perto:
        return False
    if a.get("categoria") and a.get("categoria") == b.get("categoria"):
        return True
    pa, pb = palavras(a["titulo"] + " " + a["porque"]), palavras(b["titulo"] + " " + b["porque"])
    return bool(pa and pb) and len(pa & pb) / min(len(pa), len(pb)) >= 0.4


ORDEM_G = {g: i for i, g in enumerate(GRAVIDADES)}
ORDEM_C = {"alta": 0, "media": 1, "baixa": 2}


def cmd_juntar(a):
    pasta = pasta_run(a.id)
    run = ler_run(a.id)
    brutos, ruins, invalidos = [], 0, 0
    for arq in sorted(pasta.glob("candidatos-*.jsonl")):
        itens, r = ler_jsonl(arq)
        ruins += r
        for c in itens:
            c = normaliza_achado(c, run["modo"])
            if c is None:
                invalidos += 1
            else:
                c["_fonte"] = arq.name
                brutos.append(c)
    brutos.sort(key=lambda c: (ORDEM_G[c["gravidade"]], ORDEM_C.get(c["confianca"], 1)))
    unicos = []
    for c in brutos:
        dono = next((u for u in unicos if mesmo_problema(u, c)), None)
        if dono:
            onde = f"{c['arquivo']}:{c['linha']}"
            if onde != f"{dono['arquivo']}:{dono['linha']}" and onde not in dono.get("tambem", []):
                dono.setdefault("tambem", []).append(onde)
        else:
            unicos.append(c)
    unicos.sort(key=lambda c: (c["arquivo"], c["linha"]))
    for i, c in enumerate(unicos, 1):
        c["id"] = f"C-{i:03d}"
    (pasta / "candidatos.json").write_text(json.dumps(unicos, indent=2, ensure_ascii=False), encoding="utf-8")
    foco = sum(1 for c in unicos if c["modo"] == run["modo"])
    print(f"{len(brutos)} candidatos lidos → {len(unicos)} únicos ({len(brutos) - len(unicos)} duplicados); "
          f"{invalidos} sem campos obrigatórios descartados; {ruins} linhas JSON ilegíveis")
    print(f"foco ({run['modo']}): {foco}; de passagem: {len(unicos) - foco}")
    por_g = {g: sum(1 for c in unicos if c["gravidade"] == g) for g in GRAVIDADES}
    print("gravidade: " + ", ".join(f"{g} {n}" for g, n in por_g.items()))
    print(f"CANDIDATOS: {pasta / 'candidatos.json'}")


# ------------------------------------------------------------------ relatório
ROTULO_G = {"critica": "Crítica", "alta": "Alta", "media": "Média", "baixa": "Baixa"}


def cmd_relatorio(a):
    pasta = pasta_run(a.id)
    run = ler_run(a.id)
    arq_c = pasta / "candidatos.json"
    if not arq_c.exists():
        sair("rode `juntar` antes")
    cands = {c["id"]: c for c in json.loads(arq_c.read_text(encoding="utf-8"))}
    veredictos = {}
    for arq in sorted(pasta.glob("veredictos-*.jsonl")):
        for v in ler_jsonl(arq)[0]:
            if v.get("id") in cands:
                veredictos[v["id"]] = v
    faltam = [i for i in cands if i not in veredictos]
    confirmados, incertos, refutados = [], [], []
    for cid, c in cands.items():
        v = veredictos.get(cid)
        if not v:
            continue
        ver = str(v.get("veredito", "")).lower()
        if v.get("duplicata_de") in cands and ver != "refutado":
            ver = "duplicata"
        g = str(v.get("gravidade", c["gravidade"])).lower().replace("í", "i").replace("é", "e")
        c = {**c, "gravidade": g if g in GRAVIDADES else c["gravidade"], "motivo": v.get("motivo", "")}
        for campo in ("titulo", "porque", "sugestao", "arquivo"):
            if str(v.get(campo, "")).strip():
                c[campo] = str(v[campo]).strip().lstrip("./")
        try:
            if v.get("linha"):
                c["linha"] = int(v["linha"])
                c["linha_fim"] = max(int(v.get("linha_fim") or c["linha"]), c["linha"])
        except (TypeError, ValueError):
            pass
        {"confirmado": confirmados, "incerto": incertos}.get(ver, refutados).append(c)
    contador = {}
    confirmados.sort(key=lambda c: (c["modo"] != run["modo"], ORDEM_G[c["gravidade"]], c["arquivo"], c["linha"]))
    for c in confirmados:
        pre = MODOS_VARREDURA.get(c["modo"], "ACH")
        contador[pre] = contador.get(pre, 0) + 1
        c["achado"] = f"{pre}-{contador[pre]:03d}"
    nome_modo = MODOS[run["modo"]].get("nome", run["modo"])
    foco = [c for c in confirmados if c["modo"] == run["modo"]]
    passagem = [c for c in confirmados if c["modo"] != run["modo"]]
    L = [f"# Relatório — {nome_modo}", "",
         f"Run `{run['id']}` · perfil {run['perfil']['nome']} · {run['inicio'][:16].replace('T', ' ')}", "",
         f"**{len(foco)} achado(s) do foco** e **{len(passagem)} de passagem**, todos confirmados por um "
         f"segundo agente. {len(refutados)} candidato(s) derrubado(s) na verificação, {len(incertos)} incerto(s)."]
    if faltam:
        L.append(f"\n> Atenção: {len(faltam)} candidato(s) sem veredito ({', '.join(faltam[:10])}). Não entraram.")
    if foco:
        resumo = ", ".join(f"{sum(1 for c in foco if c['gravidade'] == g)} {ROTULO_G[g].lower()}"
                           for g in GRAVIDADES if any(c["gravidade"] == g for c in foco))
        L += ["", f"Por gravidade: {resumo}."]

    def bloco(c):
        linhas = f"{c['linha']}" + (f"–{c['linha_fim']}" if c["linha_fim"] != c["linha"] else "")
        out = [f"### {c['achado']} · {ROTULO_G[c['gravidade']]} · {c['titulo']}",
               f"- **Onde:** `{c['arquivo']}:{linhas}`" + (f" (também: {'; '.join(c['tambem'])})" if c.get("tambem") else ""),
               f"- **Por que é um problema:** {c['porque']}",
               f"- **Evidência:** {c['evidencia']}",
               f"- **Sugestão:** {c['sugestao']}"]
        if c.get("motivo"):
            out.append(f"- **Verificação:** {c['motivo']}")
        return out + [""]

    L += ["", f"## 1. Foco: {nome_modo}", ""]
    if not foco:
        L += ["Nenhum achado confirmado.", ""]
    for g in GRAVIDADES:
        grupo = [c for c in foco if c["gravidade"] == g]
        if grupo:
            L += [f"#### {ROTULO_G[g]}", ""]
            for c in grupo:
                L += bloco(c)
    L += ["## 2. Achados de passagem (fora do foco)", ""]
    if not passagem:
        L += ["Nenhum.", ""]
    for c in passagem:
        L += bloco(c)
    if incertos:
        L += ["## Apêndice A — não confirmados (dependem de algo fora do código)", ""]
        L += [f"- `{c['arquivo']}:{c['linha']}` — {c['titulo']} — {c.get('motivo', '')}" for c in incertos] + [""]
    if refutados:
        L += ["## Apêndice B — derrubados na verificação", ""]
        L += [f"- `{c['arquivo']}:{c['linha']}` — {c['titulo']} — {c.get('motivo', '')}" for c in refutados] + [""]
    L += ["---", f"Para aplicar: diga quais IDs aprova (ex.: \"aprovo {confirmados[0]['achado'] if confirmados else 'SEG-001'}"
          f" e …\"). Nada foi alterado no código por esta varredura."]
    (pasta / "relatorio.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    (pasta / "achados.json").write_text(json.dumps(confirmados, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"confirmados {len(confirmados)} (foco {len(foco)}, passagem {len(passagem)}); "
          f"refutados {len(refutados)}; incertos {len(incertos)}; sem veredito {len(faltam)}")
    for c in confirmados:
        print(f"  {c['achado']:<8} {c['gravidade']:<8} {c['arquivo']}:{c['linha']} — {c['titulo']}")
    print(f"RELATORIO: {pasta / 'relatorio.md'}")


# ------------------------------------------------------------------ intocado e aprovar
def cmd_intocado(a):
    run = ler_run(a.id)
    antes, agora = run["git"], foto_git(Path(run["raiz"]))
    if not antes["head"] and not agora["head"]:
        print("INTOCADO: ? (não é repositório git; confira manualmente)")
        return
    mudou = sorted(set(antes["status"]) ^ set(agora["status"]))
    mudou += [f"   {c} (conteúdo)" for c, h in agora["arquivos"].items()
              if antes["arquivos"].get(c) not in (None, h)]
    if antes["head"] != agora["head"]:
        mudou.append(f"HEAD mudou: {antes['head'][:8]} → {agora['head'][:8]}")
    if not mudou and antes["diff_sha"] == agora["diff_sha"]:
        print("INTOCADO: sim (nenhum arquivo do projeto mudou desde o início do run)")
    else:
        print("INTOCADO: NÃO — mudanças desde o início do run:")
        for m in mudou or ["(diff diferente)"]:
            print(f"  {m}")
        sys.exit(1)


def cmd_aprovar(a):
    pasta = pasta_run(a.id)
    arq = pasta / "achados.json"
    if not arq.exists():
        sair("rode `relatorio` antes")
    achados = {c["achado"]: c for c in json.loads(arq.read_text(encoding="utf-8"))}
    pedidos = [x.upper().strip(",") for x in a.achados]
    faltam = [x for x in pedidos if x not in achados]
    if faltam:
        sair(f"IDs não encontrados: {', '.join(faltam)}. Existem: {', '.join(achados)}")
    L = [f"# Achados aprovados para implementar (run {a.id})", "",
         "Corrija SÓ estes itens. Cada um vira uma etapa do plano; nada além deles.", ""]
    for x in pedidos:
        c = achados[x]
        L += [f"## {x} · {c['gravidade']} · {c['titulo']}", f"- Onde: `{c['arquivo']}:{c['linha']}`",
              f"- Problema: {c['porque']}", f"- Evidência: {c['evidencia']}", f"- Sugestão: {c['sugestao']}", ""]
    (pasta / "aprovados.md").write_text("\n".join(L), encoding="utf-8")
    print(f"APROVADOS: {pasta / 'aprovados.md'} ({len(pedidos)} itens)")


# ------------------------------------------------------------------ CLI
def main(argv=None):
    ap = argparse.ArgumentParser(prog="regente.py", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("perfis"); s.add_argument("nome", nargs="?"); s.set_defaults(f=cmd_perfis)
    s = sub.add_parser("modos"); s.set_defaults(f=cmd_modos)
    s = sub.add_parser("misto")
    for papel in ("sessao", "implementador", "revisor", "testador", "varredor", "verificador"):
        s.add_argument(f"--{papel}", type=papel_arg)
    s.add_argument("--implementador-sessao", action="store_true", help="a sessão implementa sozinha")
    s.add_argument("--testadores", type=int)
    s.add_argument("--paralelo", type=int)
    s.set_defaults(f=cmd_misto)
    s = sub.add_parser("iniciar"); s.add_argument("--modo", required=True); s.add_argument("--perfil")
    s.add_argument("--pedido"); s.set_defaults(f=cmd_iniciar)
    s = sub.add_parser("lotes"); s.add_argument("id"); s.add_argument("--max-kb", type=int, default=None)
    s.add_argument("--caminho", nargs="+"); s.set_defaults(f=cmd_lotes)
    s = sub.add_parser("juntar"); s.add_argument("id"); s.set_defaults(f=cmd_juntar)
    s = sub.add_parser("relatorio"); s.add_argument("id"); s.set_defaults(f=cmd_relatorio)
    s = sub.add_parser("intocado"); s.add_argument("id"); s.set_defaults(f=cmd_intocado)
    s = sub.add_parser("aprovar"); s.add_argument("id"); s.add_argument("achados", nargs="+")
    s.set_defaults(f=cmd_aprovar)
    a = ap.parse_args(argv)
    a.f(a)


if __name__ == "__main__":
    main()
