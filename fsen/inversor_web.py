"""v1.49.7 (REQ-ATV-009) – busca na INTERNET o manual/catálogo de QUALQUER inversor e extrai os dados de entrada para o
filtro ativo (AHF/SVG) e o estudo ATP: tecnologia de entrada (reator CA, indutor CC, AFE + LCL, 12/18 pulsos…), indutâncias,
capacitor CC, EMC e chaveamento – cada valor com URL e trecho do documento do FABRICANTE. O que não for achado fica vazio
(vira PREMISSA na plataforma); nada é estimado.

Mesmo caminho de IA da leitura de pedidos (fsen/leitor_ia.config_ia): Claude Code pela assinatura (WebSearch/WebFetch) ou
API Anthropic (ferramentas de servidor web_search/web_fetch). Provedores compatíveis com OpenAI não têm busca: erro claro.
"""
import json
import os

CAMPOS = {
    "inversor_modelo": "string", "inversor_codigo_tipo": "string", "inversor_entrada": "string",
    "inversor_reator_uh": "number", "inversor_reator_a": "number", "inversor_reator_pct": "number",
    "inversor_indutor_cc_pct": "number", "inversor_cdc_uf_kw": "number", "inversor_cx_uf": "number",
    "inversor_chaveamento_khz": "number", "inversor_thdi_pct": "number",
    "inversor_lcl_l1_uh": "number", "inversor_lcl_c_uf": "number", "inversor_lcl_l2_uh": "number",
}

INSTRUCAO = """Você é engenheiro de aplicação de inversores de frequência e filtros ativos de harmônicas. Pesquise na internet o
MANUAL/CATÁLOGO/DESIGN GUIDE do FABRICANTE do inversor informado e chame a ferramenta `registrar_inversor` com os dados de ENTRADA.
Regras:
- Só documentos do fabricante (site oficial: danfoss.com, abb.com, se.com, weg.net, siemens.com, yaskawa.com, rockwellautomation.com,
  carrier.com, eaton.com, mitsubishielectric.com…). Fórum, revenda ou blog não valem como fonte.
- inversor_entrada entre "sem" (6 pulsos sem reator nem indutor), "reator_ca", "indutor_cc", "ca_cc", "12p", "18p", "afe" (retificador
  ativo com filtro LCL), "passivo" (6 pulsos + filtro harmônico passivo) – a configuração PADRÃO do modelo/tamanho informado; se depender
  do código de tipo/opção, diga em `observacoes` qual caractere do código define e use o código, se informado.
- Valores numéricos só se estiverem no documento (reator em µH e A ou %, indutor CC em %, capacitor CC em µF/kW, EMC em µF,
  chaveamento de fábrica em kHz para o tamanho, THDi declarado, LCL do AFE). NÃO estime: omita o que não achar.
- `fontes`: uma entrada por valor, com o campo, a URL do documento e um trecho curto (até 15 palavras) copiado dele.
- `observacoes`: dependências de tamanho/opcional e o que não foi achado.
"""


def _ferramenta():
    props = {k: {"type": v} for k, v in CAMPOS.items()}
    props["fontes"] = {"type": "array", "items": {"type": "object", "properties": {
        "campo": {"type": "string"}, "url": {"type": "string"}, "trecho": {"type": "string"}}}}
    props["observacoes"] = {"type": "array", "items": {"type": "string"}}
    return {"name": "registrar_inversor", "description": "Registra os dados de entrada do inversor achados no manual do fabricante.",
            "input_schema": {"type": "object", "properties": props, "required": ["fontes"]}}


def _catalogo():
    """Tabela de fabricantes já pesquisada (dados/inversores_tecnologias.yaml → catalogo_fabricantes): ponto de partida."""
    try:
        from .atp_ativo import tecnologias_inversor
        cat = tecnologias_inversor().get("catalogo_fabricantes") or {}
    except Exception:
        return ""
    return "\n".join(f"- {v.get('nome')}: entrada {v.get('entrada')}; {v.get('espectro')}; chaveamento {v.get('chaveamento')}; "
                     f"{v.get('identificacao')}; fonte {v.get('fonte')}" for v in cat.values())


def _pedido_txt(modelo, codigo, tensao_v, kw):
    cat = _catalogo()
    return (f"Inversor: {modelo or '(não informado)'}\nCódigo de tipo da plaqueta: {codigo or '(não informado)'}\n"
            f"Rede: {tensao_v or '?'} V; potência por inversor: {kw or '?'} kW"
            + (f"\n\nJá pesquisado (ponto de partida – CONFIRME no documento do fabricante e use o código/tamanho):\n{cat}" if cat else ""))


def _via_claude_code(pc, msg):
    import subprocess, tempfile
    from .leitor_ia import _claude_cli
    exe = _claude_cli()
    if not exe:
        raise RuntimeError("Claude Code não encontrado. Instale (claude.com/claude-code) e faça login com sua conta Claude.")
    prompt = (f"{INSTRUCAO}\nUse WebSearch e WebFetch. Responda SOMENTE com um objeto JSON com estes campos (omita os desconhecidos):\n"
              + json.dumps(_ferramenta()["input_schema"]["properties"], ensure_ascii=False) + f"\n\n{msg}")
    cmd = [exe, "-p", "--output-format", "json", "--model", pc["modelo"], "--allowedTools", "WebSearch,WebFetch"]
    if pc.get("esforco"):
        cmd += ["--effort", pc["esforco"]]
    r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, encoding="utf-8", timeout=900,
                       cwd=tempfile.gettempdir(), creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if r.returncode != 0 and not r.stdout.strip():
        raise RuntimeError(f"Claude Code retornou erro: {(r.stderr or r.stdout)[:300]}")
    out = json.loads(r.stdout)
    if out.get("is_error"):
        raise RuntimeError(f"Claude Code: {str(out.get('result'))[:300]}")
    txt = str(out.get("result", ""))
    return json.loads(txt[txt.find("{"): txt.rfind("}") + 1])


def _via_api(pc, msg):
    import anthropic
    from .leitor_ia import carregar_chaves
    carregar_chaves()
    cli = anthropic.Anthropic(api_key=os.environ.get(pc.get("env_chave") or "ANTHROPIC_API_KEY"))
    tools = [{"type": "web_search_20260318", "name": "web_search", "max_uses": 8},
             {"type": "web_fetch_20260318", "name": "web_fetch", "max_uses": 8}, _ferramenta()]
    extra = {"output_config": {"effort": pc["esforco"]}} if pc.get("esforco") else {}
    msgs = [{"role": "user", "content": msg + "\n\nPesquise e depois chame registrar_inversor."}]
    for _ in range(8):
        resp = cli.messages.create(model=pc["modelo"], max_tokens=16000, system=INSTRUCAO, tools=tools,
                                   tool_choice={"type": "auto"}, messages=msgs, extra_body=extra or None)
        dados = next((b.input for b in resp.content if b.type == "tool_use" and b.name == "registrar_inversor"), None)
        if dados is not None:
            return dados
        if resp.stop_reason == "pause_turn":            # busca longa no servidor: devolve o turno para continuar
            msgs.append({"role": "assistant", "content": resp.content})
            continue
        txt = "".join(getattr(b, "text", "") for b in resp.content)
        if "{" in txt:
            return json.loads(txt[txt.find("{"): txt.rfind("}") + 1])
        msgs += [{"role": "assistant", "content": resp.content},
                 {"role": "user", "content": "Chame agora registrar_inversor com o que achou (omita o que não achou)."}]
    raise RuntimeError("a pesquisa não terminou (limite de passos)")


def buscar(modelo, codigo="", tensao_v=None, kw=None, provedor=None):
    """Pesquisa o manual do inversor. Devolve o dict de CAMPOS + fontes + observacoes + _fonte (provedor/modelo de IA)."""
    from .leitor_ia import config_ia, status_provedores
    if not (modelo or codigo):
        raise ValueError("informe o modelo ou o código de tipo do inversor")
    cfg = config_ia()
    provedor = provedor or cfg.get("provedor_padrao", "claude")
    pc = cfg["provedores"][provedor]
    if not status_provedores().get(provedor, {}).get("pronto"):
        raise RuntimeError(f"IA '{provedor}' não está pronta (chave/login) – configure em Configurações > IA")
    msg = _pedido_txt(modelo, codigo, tensao_v, kw)
    if pc["tipo"] == "claude_code":
        d = _via_claude_code(pc, msg)
    elif pc["tipo"] == "anthropic":
        d = _via_api(pc, msg)
    else:
        raise RuntimeError(f"o provedor '{provedor}' não tem busca na internet – use Claude (assinatura ou API)")
    d["_fonte"] = f"IA com busca na web – {pc['nome']} / {pc['modelo']}"
    return d


def aplicar(p, d):
    """Resultado da busca → PedidoAtivo (só preenche o que veio com fonte). Devolve a lista do que foi preenchido."""
    from .leitor_ativo import aplicar_inversor
    fontes = [f for f in (d.get("fontes") or []) if f.get("url")]
    com_fonte = {f.get("campo") for f in fontes}
    dd = {k: v for k, v in d.items() if k in CAMPOS and (k in com_fonte or k in ("inversor_modelo", "inversor_codigo_tipo"))}
    if "inversor_reator_pct" in dd:
        p.drv_l_pct = float(dd.pop("inversor_reator_pct"))
    for k, at in (("inversor_cdc_uf_kw", "drv_cdc_uf_kw"), ("inversor_cx_uf", "drv_cx_uf"), ("inversor_lcl_l1_uh", "drv_lcl_l1_uh"),
                  ("inversor_lcl_c_uf", "drv_lcl_c_uf"), ("inversor_lcl_l2_uh", "drv_lcl_l2_uh")):
        if k in dd:
            setattr(p, at, float(dd.pop(k)))
    txt = "; ".join(f"{f.get('campo')}: {f.get('url')} – \"{f.get('trecho', '')}\"" for f in fontes)
    dd["inversor_fonte"] = ((getattr(p, "drv_fonte", "") or "") + ("; " if getattr(p, "drv_fonte", "") else "")
                            + f"{d.get('_fonte', 'busca na web')}: {txt}")[:2000]
    lac = aplicar_inversor(p, dd)
    return sorted(k for k in d if k in CAMPOS and k in com_fonte), lac
