"""Ajuda embutida para quem usa a plataforma pela primeira vez (v1.18.0).

Três camadas, sem manual para ler:
  1. DICAS – passar o mouse no "?" de cada campo mostra o que ele faz, de onde vem o valor e o padrão Electric.
     Ficam TODAS aqui (um lugar só para manter); `instalar_dicas()` coloca a dica em qualquer campo que ainda não tenha.
  2. PASSO A PASSO – na barra lateral, o roteiro da tela aberta (o que fazer agora, o que vem depois).
  3. ASSISTENTE – pergunta livre ("por que deu 400 kvar?", "o que é FD?", "deu erro, e agora?"): responde com a mesma IA
     configurada para ler os pedidos, sabendo em que tela o usuário está, o que preencheu, o último log e o último erro.
     Todo erro mostrado na tela fica registrado (~/.fsen/erros.log) e ganha o botão "Explicar este erro".
Perguntas e respostas ficam em ~/.fsen/ajuda_historico.jsonl – o desenvolvedor vê as dúvidas mais comuns e melhora as dicas.
"""
from __future__ import annotations

import datetime as _dt
import json
import os
import traceback

PASTA = os.path.join(os.path.expanduser("~"), ".fsen")
ARQ_ERROS = os.path.join(PASTA, "erros.log")
ARQ_HIST = os.path.join(PASTA, "ajuda_historico.jsonl")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ------------------------------------------------------------------------------------------------ 1. dicas por campo
DICAS = {
    'Amortecimento por ramo (q; 0 = sintonizado)': 'Fator de qualidade do ramo com resistor em paralelo com o indutor. Zero = ramo sintonizado puro. Valor menor = mais amortecido e com mais perda.',
    'Modelo do filtro ativo no estudo ATP': 'Referência calculada = conversor ideal, rápido, para comparar alternativas. Completo = chaves, barramento CC e controle digital; mais lento e mais próximo do equipamento. Nenhum dos dois tem validação de campo.',
    'Potência de cada trafo (kVA)': 'Potência de um transformador. O total é este valor vezes o nº de trafos em paralelo; cada um entra no ATP como um ramo separado.',
    'Gerar as opções de sintonizado (topologia × construção) para eu escolher': 'Monta e compara as combinações de ramos (5ª, 7ª, 11ª) e de construção (capacitor e indutor) para você escolher uma.',
    'Modelo da carga no estudo ATP': 'Inversores = ponte de diodos com os dados do inversor; carga medida = cargas mistas pela corrente harmônica MEDIDA por ordem (ex.: secundário do trafo). Automático escolhe a medição se não houver inversores cadastrados.',
    'Modelo do inversor (plaqueta / código)': 'Fabricante e modelo do inversor de campo (foto da plaqueta). Usado pela busca do manual na internet.',
    'Buscar manual do inversor na internet': 'A IA procura o manual/catálogo do fabricante e preenche os dados de entrada com URL e trecho; o que não achar fica PREMISSA. 1 a 5 min.',
    'Código de tipo da plaqueta (se houver)': 'Código completo da plaqueta – define reator, AFE, 12 pulsos etc. em famílias com regra no manual (ex.: VACON NX).',
    'Tecnologia de entrada do inversor': 'Sem reator, reator CA, indutor CC, 12/18 pulsos, AFE + LCL ou filtro passivo. Desconhecida: use o pior caso (sem reator nem indutor).',
    'Reator CA (µH/fase)': 'Indutância do reator de entrada pelo manual (ex.: VACON CHK-0520 = 65 µH). Com a corrente vira % da base do inversor.',
    'Reator CA: corrente (A)': 'Corrente nominal do reator (A) – junto com µH calcula o %.',
    'ou reator CA (%)': 'Impedância do reator em % se o manual der assim (usada se µH/A não forem informados).',
    'Indutor CC (% equivalente)': "Indutor no barramento CC em % equivalente de reator CA (ex.: Siemens: equivale a 3 %; Danfoss 'UK 4 %').",
    'Capacitor CC (µF/kW)': 'Capacitância do barramento CC por kW pelo manual; 0 = 40 µF/kW calibrado em barra firme (PREMISSA).',
    'Capacitores EMC X (µF/fase)': 'Capacitores do filtro RFI/EMC de entrada por fase; 0 = premissa 3 µF.',
    'LCL: L lado conversor (µH)': 'Indutor do lado do conversor do filtro LCL do AFE (dado do fabricante).',
    'LCL: C (µF/fase)': 'Capacitor do filtro LCL do AFE por fase (dado do fabricante).',
    'LCL: L lado rede (µH)': 'Indutor do lado da rede do filtro LCL do AFE (dado do fabricante).',
    'Chaveamento do inversor (kHz)': 'Frequência de chaveamento (parâmetro do inversor). 0 = premissa 2 kHz.',
    'Fonte dos dados do inversor': 'Manual, tabela, página ou foto da plaqueta – vai para as premissas do relatório ATP.',
    'Casos extras do ATP (opcional)': 'Casos de sensibilidade além do caso real (cada um ≈ 2 min).',
    "Acionamento das cargas não lineares": "Muda o dimensionamento por um fator de até 8: 6 pulsos sem indutor ≈ 90–120 % THDi; com "
        "indutor CC/reator 35–45 % (Danfoss VLT tem indutor CC embutido); retificador ativo ≤ 5 %. Confirme pela placa/código.",
    "Disjuntor reserva do QGBT (A)": "Corrente nominal dos disjuntores livres onde o filtro será ligado. A plataforma confere se o "
        "disjuntor de cada painel (1,25 × corrente) cabe; se não, divida em mais painéis.",
    "Quantidade de disjuntores reserva": "Quantos disjuntores reserva existem – um por alimentador de painel.",
    "Supervisório do cliente": "Ex. 'Schneider PME + EBO'. Com PME/ION a proposta especifica medidor Schneider ION; senão classe A com Modbus TCP.",
    "Janela para intervenção no QGBT": "Horário liberado pelo cliente para desligar o QGBT (ex. 22 h às 4 h). Vai para a proposta.",
    "Proposta em 2 etapas (medição + orientativa)": "Etapa 1 firme: medição classe A 7 dias + estudo; Etapa 2: filtro orientativo, "
        "confirmado após a medição. Use quando não há medição confiável.",
    "Aquecimento do ar dentro do painel (°C)": "Diferença entre o ar da sala e o ar que entra nos módulos dentro do painel (premissa 5 °C; até 10 °C com recirculação). O estudo usa para a sala climatizada, ventilada e fechada.",
    "Garantia (meses)": "Garantia ofertada (equipamento, instalação e desempenho harmônico – nunca redução de consumo).",
    "Relatórios na garantia": "Ex. 'trimestrais' – relatórios de funcionamento com os dados do medidor durante a garantia.",
    "Limite de corrente do módulo – set point (%)": "Set point 'Current limit' do módulo (0 = 100 %). Ex.: 80 % num módulo de 150 A "
        "= 120 A úteis. O estudo ATP (3.3) mostra a temperatura do IGBT, a corrente máxima × temperatura do ar e a origem de cada dado.",
    "Total de módulos instalados": "Sua escolha (0 = a plataforma dimensiona). O estudo ATP traz a sugestão da plataforma pelo pior "
        "caso e confere se a escolha atende, inclusive com 1 módulo em falha.",
    "Módulos desligados (reserva fria)": "Módulos que ficam desligados e só entram se outro falhar. 0 = todos ligados dividindo a "
        "corrente (N+1 quente). O ATP simula só os ligados.",
    "Módulos no estudo ATP": "Em operação: simula sem o módulo reserva (N+1), o caso de projeto. Todos: inclui a reserva, para ver "
        "se a capacidade total resolve. O estudo traz a tabela de carregamento (instalados, reserva, simulados, % de carga, limitação "
        "por capacidade ou di/dt e módulos necessários).",
    "Justificativa para usar medição inconsistente": "Trava da plataforma: medição com inconsistência física não entra no projeto "
        "(carga, estudo ATP, documentos) sem justificativa técnica escrita. Recomendado: não usar e pedir nova medição classe A.",
    "Usar a medição de campo no projeto": "Sim: a medição entra em todo o estudo – carga, estudo ATP (casos de medição e validação "
        "do modelo), consulta ao fabricante e documento mestre. Não: somente dados de placa (lista de cargas e tipo de conversor); "
        "a medição fica registrada como não usada, com o motivo.",
    "Motivo da base da carga": "Justificativa da base escolhida (medição, medição corrigida ou dados de placa). Com 'Dados de "
        "placa' a medição de campo não entra em nada – nem no estudo ATP – e o documento mestre registra que foi descartada e por quê.",
    "Estudo de alta frequência no ATP": "Simulação no ATP-EMTP (mesmo programa do ATPDraw) do filtro ativo chaveando com os "
        "inversores e o transformador: verifica se o AHF dá conta do di/dt dos retificadores (com e sem reator de entrada), "
        "ressonâncias, ondulação de chaveamento nos capacitores EMC dos inversores, tensão de 2–150 kHz na barra e perdas no "
        "trafo. Gera relatório em PT e EN e entra no documento mestre (anexo H). Automático = roda quando há inversores e o ATP "
        "está instalado.",
    # v1.47.0 – documento mestre: sistema elétrico do cliente e medição
    "Ponto de medição": "Onde o analisador foi ligado (ex. secundário do trafo, entrada do QGBT); vai para o documento mestre.",
    "Período da medição": "Datas, integração (1 min / 10 min) e quantas cargas estavam ligadas durante a medição.",
    "Divergências e lacunas nos documentos de campo": "Uma por linha: o que não fecha entre desenho, foto e relatório; cada linha vira ponto de espera.",
    "Estatística das tabelas": "Máximo, P95 ou média; diga se o espectro veio de tabela ou foi lido de gráfico.",
    # v1.44.0 – conferência da medição × dados de placa (filtro ativo)
    "Tensão de linha medida (V)": "Tensão de linha média do analisador; comparada com a nominal e com o medidor do painel.",
    "FP verdadeiro do relatório": "FP total do relatório. Com THDi alto ele não pode ser alto: FP ≤ FP deslocamento / √(1 + THDi²).",
    "THDi do relatório com carga (%)": "THDi no momento de maior corrente; conferido contra P, V, I e o medidor do painel.",
    "THDv medido (%)": "Distorção de tensão de fundo da rede – vale mesmo quando a carga vem da placa.",
    "Correntes por fase IA / IB / IC (A)": "Correntes no momento de maior carga; desvio > 10 % com carga trifásica aponta TC errado.",
    "Cargas ligadas na medição": "Quantas cargas principais estavam ligadas durante a medição (ex.: 2 chillers).",
    "Cargas no pior caso": "Quantas funcionam juntas no pior caso; se for maior, a medição é multiplicada.",
    "Cargas medidas em dias diferentes": "Marque se cada carga foi medida num dia: somar picos de dias diferentes superestima.",
    "Painel: tensão de linha (V)": "Multimedidor fixo do painel; se a tela mostrar fase-neutro, multiplique por 1,732.",
    "Painel: corrente média (A)": "Corrente média no multimedidor fixo do painel, no mesmo instante da potência.",
    "Painel: potência ativa (kW)": "Potência ativa total no multimedidor fixo do painel.",
    "Painel: THDi (%)": "THDi na tela de harmônicas do multimedidor; 0 = calculado por P, V e I.",
    "Base da carga": "Medição como está, medição com o THDi corrigido ou dados de placa; a escolha e o motivo vão ao memorial.",
    "Posição dos TC": "Lado da rede (entrada do QGBT) ou da carga; com vários módulos do lado da rede entra um 2º jogo de TC em oposição.",
    "Módulos reserva (N+1)": "Módulos a mais além dos necessários; todos dividem a corrente e, se um parar, os outros cobrem. Automático: 1 a partir de 3 módulos.",
    "Módulos por gabinete (máx.)": "Limite de módulos por gabinete 800 × 800 (CoePower: 5 em 400 V, 4 em 690 V). Divide por igual: 7 → 4 + 3.",
    "Disjuntores": "1ª opção (padrão): vertical – módulos empilhados, barramento vertical traseiro e SÓ um disjuntor geral por painel, sem disjuntor por módulo (os módulos têm fusível interno; cada painel com o máximo de módulos do fabricante; se faltar, outro painel). 2ª opção: arranjo anterior com disjuntor por módulo + geral em cada gabinete, para o cliente que pede disjuntor por módulo. A memória de cálculo confere o curto no barramento (térmico e dinâmico), nos ramais dos módulos e a energia incidente com o geral único.",
    "Disjuntor disponível no QGBT (A, 0 = não sei)": "Saída reserva do QGBT do cliente para o filtro; confere se cada alimentador cabe (1,25 × corrente).",
    "Comprimento do alimentador QGBT → painel (m)": "Comprimento do cabo de cada gabinete: entra no cabo (Iz), na queda de tensão (≤ 2 %) e no curto no barramento do gabinete.",
    "Comprimento do cabo dos TC (m)": "Do QGBT aos bornes -X1: até 15 m par 2,5 mm², até 30 m 4 mm², acima 6 mm²; define a carga em VA do TC.",
    "Alimentadores na mesma bandeja": "Marcado: fator de agrupamento com todos os cabos dos gabinetes juntos (IEC 60364-5-52 B.52.20 / NBR 5410 tab. 42).",
    "TC auxiliar (TC na rede + vários módulos)": "2º jogo de TC no alimentador do filtro, em oposição aos da entrada. Secundário 1 A (4000/5 = 800/1) é o padrão.",
    "Usar esta base da carga": "Aplica a base escolhida aos campos de carga; refaça o Dimensionar depois.",
    # v1.43.0 – filtro ativo e triagem dos arquivos (os widgets têm help= na linha seguinte)
    "Arquivos: medição (xlsx, csv, txt), relatório de QEE, unifilar, placa do trafo, pedido (pdf, docx, imagens)": "Solte tudo o que recebeu, inclusive .zip: a "
        "plataforma abre os .zip, separa os relatórios de QEE, os transformadores e os desenhos e pergunta qual usar antes de ler.",
    "Composição dos módulos": "Tudo no mesmo módulo AHF ou AHF (harmônicas) + SVG (reativo/desequilíbrio). Automática compara as duas.",
    "Prioridade quando faltar capacidade": "Qual função o módulo mantém quando a demanda passa da capacidade (harmônicas, reativo ou "
        "desequilíbrio primeiro).",
    "Custo do SVG por ampère (× AHF)": "Preço relativo do SVG por ampère comparado ao AHF, usado na escolha automática da composição.",
    "Relatório de QEE do ponto de ligação (base do dimensionamento)": "O equipamento é dimensionado com os números deste relatório: escolha "
        "a medição na barra onde ele será ligado (secundário do trafo, QGBT).",
    "Relatórios de apoio (só referência, não somam com o ponto de ligação)": "Medições de cada carga e da entrada/PAC: vão para a IA só como "
        "referência. Desmarque os que não têm relação com o ponto.",
    "Transformador que alimenta o ponto de ligação": "Trafo da barra do equipamento: o kVA e a impedância entram no curto-circuito e na "
        "IEEE 519. Sugestão: o citado no relatório base.",
    "Pesquisar componente, projeto ou painel": "Procura no catálogo da plataforma, na biblioteca do Drive, nas pastas de PROJETOS e nos "
                                               "painéis aprovados. Pesquise antes de cadastrar algo novo.",
    "Fonte dos dados (catálogo / página do fabricante)": "Obrigatório: de onde saíram o código e as medidas (link da página do produto ou "
                                                         "catálogo e edição). Sem fonte o componente não entra na biblioteca.",
    "Marca dos componentes": "Fabricante dos componentes do painel: Padrão Electric, ABB, Schneider, Siemens, WEG ou Epcos. O reator é "
                             "sempre Electric. Os capacitores da marca entram no cálculo da sintonia; a contatora (comum AC-3/AC-1 com "
                             "reator em série, ou AC-6b) é conferida no estudo de transitórios contra o pico de fechamento do catálogo.",
    # ---- barra lateral / geral
    "Tipo de filtro": "Escolha o produto: filtro senoidal (saída de inversor → motor), banco de capacitores dessintonizado "
                      "(correção de FP com reator, padrão Electric FD 8,16 %) ou filtro sintonizado (5ª/7ª/11ª, quando a "
                      "distorção é alta). Na dúvida entre dessintonizado e sintonizado, carregue a medição: a plataforma sugere.",
    "Menu": "Nova solicitação = projeto do zero. Ajuste manual = mexer num projeto já gerado e ressimular. Conferir proposta = "
            "comparar o que o fornecedor cotou com o especificado.",
    "IA para ler os pedidos": "Qual IA lê e-mails, relatórios e planilhas. 'Claude – sua assinatura' usa o Claude Code logado "
                              "no computador (sem custo extra). Sem IA a leitura é por regras simples e você confere tudo.",
    "Modelo Claude": "Modelo usado na leitura. O padrão já é o recomendado; troque só se o suporte pedir.",
    "Esforço": "Quanto a IA 'pensa' antes de responder. Alto = leitura mais cuidadosa de relatórios longos (mais lento).",
    "Testar IA": "Faz uma pergunta curta para a IA e mostra se está respondendo. Use quando a leitura falhar.",
    "Pasta onde ficam os projetos": "Onde a plataforma grava cada projeto (uma pasta por cliente, uma subpasta por projeto "
                                    "com data e hora). A escolha fica lembrada no seu usuário do Windows.",
    # ---- filtro senoidal
    "Cliente": "Nome do cliente como vai sair nos documentos e no nome da pasta.",
    "CNPJ": "Opcional – sai na proposta.", "Cidade/UF": "Opcional – sai na proposta.",
    "Quantidade": "Quantos filtros iguais. Afeta só proposta e pedidos aos fornecedores.",
    "Contato": "Pessoa do cliente (sai na proposta).", "E-mail": "E-mail do contato (sai na proposta).",
    "Topologia": "LC = indutor + capacitor (padrão). LCL = mais um indutor do lado do motor, para cabos longos ou dv/dt baixo.",
    "Revenda": "Marque se o filtro é para revenda – muda textos e margens da proposta.",
    "Tensão (V)": "Tensão de linha na saída do inversor (fase-fase).",
    "Corrente do filtro (A)": "Corrente nominal do filtro – normalmente a corrente nominal do inversor (não a do motor).",
    "Freq. rede (Hz)": "Frequência da rede de alimentação (60 Hz no Brasil).",
    "fs chaveamento (kHz, 0 = padrão do inversor)": "Frequência de chaveamento do inversor. Deixe 0 para usar o valor típico "
                                                     "do modelo informado; informe se o cliente souber (vem no parâmetro do inversor).",
    "Inversor": "Fabricante e modelo do inversor (ex.: WEG CFW11). Ajuda a IA a achar fs e limites.",
    "Corrente inversor (A)": "Corrente nominal do inversor.",
    "f saída mín (Hz)": "Menor frequência de operação do motor.", "f saída máx (Hz)": "Maior frequência de operação do motor.",
    "Motor (cv)": "Potência do motor.", "Corrente motor (A)": "Corrente nominal do motor (placa).",
    "FP motor": "Fator de potência do motor (placa).", "Fator de serviço": "Fator de serviço do motor (placa, ex.: 1,15).",
    "Cabo (m)": "Comprimento do cabo entre o filtro/inversor e o motor – decide reflexão de onda e Vpico.",
    "Vpico máx (V)": "Pico de tensão máximo admitido no motor (NEMA MG1 parte 31 ou dado do fabricante).",
    "dv/dt máx (V/µs)": "Taxa de subida máxima admitida no motor.",
    "Rise time mín (µs)": "Tempo de subida mínimo admitido no motor.",
    "Seção do cabo ao motor (mm², 0 = automática)": "Seção do cabo do motor. 0 = a plataforma escolhe pela corrente.",
    "Cabos em paralelo por fase (0 = automático)": "Número de cabos por fase. 0 = automático.",
    "Cabo blindado (VFD)": "Marque se o cabo ao motor é blindado para inversor (muda a capacitância do cabo).",
    "Centro-estrela ao barramento CC (all-pole)": "Liga o centro-estrela dos capacitores ao barramento CC (filtro all-pole, "
                                                   "reduz também a tensão de modo comum).",
    "Aplicação": "Texto livre da aplicação (bomba, ventilador…).",
    "Cole aqui o e-mail do cliente": "Cole o e-mail do pedido. Junto com os anexos, a IA preenche os campos; depois confira.",
    "Anexos (PDF, imagem, DOCX)": "Arraste pedido, placa do motor/inversor, fotos, folhas de dados. Tudo é lido pela IA.",
    "🔎 Ler solicitação": "Lê o e-mail e os anexos e preenche os campos. Os valores lidos aparecem marcados; confira antes de dimensionar.",
    "Topologias": "Quais topologias a plataforma avalia na otimização.",
    "Prioridade do projeto": "O que pesa mais na escolha da solução: custo, perdas ou desempenho.",
    "⚙️ Dimensionar, simular e gerar todos os documentos": "Roda tudo: cálculo, simulação, projeto do indutor por elementos finitos, "
                                                           "memorial, especificações, desenhos e proposta. Pode levar alguns minutos.",
    # ---- banco / sintonizado
    "Usar medição do ícone QEE": "Usa os resultados (resumo/ficha/anexo) gerados pela Plataforma de Estudos – ícone QEE.",
    "A medição foi feita na barra onde o filtro será ligado?": "Se a medição foi em outro ponto, a plataforma ajusta a corrente "
                                                               "e a distorção para a barra do filtro.",
    "Usar estudo de proteção / curto": "Usa o estudo de proteção/curto (PDF do ícone de proteção) para tirar Scc, X/R e cenários da barra.",
    "Estudo": "Escolha o PDF do estudo de proteção.",
    "Barra/equipamento onde o filtro será ligado (como no estudo)": "Digite o nome da barra como aparece no estudo (ex.: QDF-03).",
    "Barra do estudo (confira)": "Barra encontrada no estudo – confira se é a certa.",
    "E-mail / pedido do cliente": "Cole o pedido. Junto com a medição e o estudo, a IA extrai kvar, tensão, harmônicas, trafo…",
    "🔎 Ler solicitação e medições": "Lê pedido, medição e estudo e propõe o banco com a justificativa. Confira as lacunas listadas.",
    "Como dimensionar o montante (kvar)": "Reativo das medições = o que a medição pede, sem folga. Com folga Electric = soma "
                                          "crescimento + perdas do trafo e garante o necessário mesmo perdendo 1–2 estágios "
                                          "(ex.: Panatlântica 300 → 400 kvar). A outra opção aparece como referência.",
    "Folga p/ crescimento (%)": "Margem para aumento de carga (padrão 15 %). Só vale no modo 'Com folga Electric'.",
    "Estágios de reserva (N-k)": "Quantos estágios podem falhar e o banco ainda entregar o necessário. Automático: 2 a partir de 250 kvar.",
    "Medição na BT (somar perdas reativas do trafo)": "Se a medição foi no secundário, soma o reativo consumido pelo próprio trafo.",
    "Acesso ao painel": "Frontal/traseiro: prof. 800, capacitores na frente, reatores atrás (padrão AGCO/Panatlântica). "
                        "Frontal: prof. 400, painel mais largo.",
    "Projeto / local": "Identificação do projeto/local (sai nos documentos).",
    "Tensão da rede (V)": "Tensão de linha da barra onde o banco será ligado (ex.: 380, 415, 440 V).",
    "Frequência (Hz)": "Frequência da rede.",
    "Estágios (kvar efetivos na rede, separados por +)": "kvar que cada estágio entrega NA REDE (já com o efeito do reator), "
                                                        "ex.: 50+50+50+50. O capacitor (maior, ex.: 3×25 kvar 525 V) a plataforma escolhe.",
    "Quantidade de bancos/filtros": "Quantos painéis iguais (afeta pedidos e proposta).",
    "Ambiente (°C)": "Temperatura do local do painel (padrão 40 °C) – entra na ventilação e nos reatores.",
    "Harmônica de cada ramo (na ordem dos estágios)": "Sintonizado: ordem de cada ramo, ex.: 5,5,7,11.",
    "Nr = fator × h": "Sintonizado: sintonia um pouco abaixo da harmônica (padrão 0,94 × h; Electric 4,4–4,8 na 5ª).",
    "DHTi drenada da rede (%)": "Sintonizado: distorção de corrente que o filtro vai absorver (informativo para a proposta).",
    "Pasta do projeto antigo": "Caminho completo da pasta de um projeto antigo (ex.: G:\\Drives compartilhados\\Engenharia\\1 - SERVIÇOS\\…\\PROJETO). "
                               "Os documentos são copiados para %LOCALAPPDATA%\\FSEN\\referencias para a IA estudar.",
    "Nome curto (ex.: CVI_sintonizado)": "Nome da subpasta da cópia local (sem espaços longos). Vazio = nome da pasta de origem.",
    "Copiar para a biblioteca": "Copia só documentos (PDF, Word, Excel, e-mail, CAD, ATP/PTW) até 25 MB cada – sem fotos e vídeos, "
                                "para gastar pouco espaço no computador.",
    "Apagar as cópias locais (liberar espaço)": "Apaga a pasta %LOCALAPPDATA%\\FSEN\\referencias inteira (o Drive não é tocado).",
    "Observação da aprovação (o que ficou bom / o que corrigir)": "Fica gravada junto do painel aprovado na biblioteca – o próximo projeto "
                                                                    "mostra de qual painel partiu e esta observação.",
    "Entrada dos cabos do cliente no disjuntor geral": "Por onde chegam os cabos de alimentação do cliente: por baixo (flange com prensa-cabos na "
                                                         "base) ou por cima (flange no teto). Muda o 3D, o 2D e a lista; os cabos são "
                                                         "calculados pela NBR 5410 (cabos em paralelo) pela corrente do disjuntor geral.",
    "Aprovar painel": "Salva o arranjo deste painel (afastamentos, fileiras, canaletas, reatores) na BIBLIOTECA_PAINEIS do Drive como "
                      "APROVADO; os próximos projetos do mesmo tipo partem do último aprovado (motor de experiência).",
    "Construção do filtro sintonizado": "Padrão: reator trifásico + capacitor trifásico seco PPM (ex. TDK série F). Robusta "
                                        "(ex. Pirelli Gravataí, a maior entrega de sintonizados da Electric): 3 reatores monofásicos de 2 colunas "
                                        "por ramo + capacitor trifásico impregnado em óleo – mais robusto térmica e mecanicamente, para serviço pesado.",
    "3 reatores monofásicos de 2 colunas por ramo": "Usa 3 reatores monofásicos em vez de 1 trifásico (correntes altas – ex. Cootrans 2016).",
    "Fator de dessintonia": "FD 8,16 % (Nr 3,5, 210 Hz) é o padrão Electric. FD 14 % (Nr 2,67) quando há 3ª harmônica relevante.",
    "k = I_projeto / I60": "Corrente de projeto do reator ÷ corrente a 60 Hz (padrão 1,3 dessintonizado / 1,8 sintonizado).",
    "Fator de qualidade FQ": "Fator de qualidade do reator (padrão 60 dessintonizado / 100 sintonizado).",
    "Tolerância de L (±%)": "Tolerância de indutância exigida do fabricante (Electric: ±2 %).",
    "Classe térmica": "Classe de isolação térmica do reator (Electric: F, 155 °C).",
    "Enrolamento": "Material do enrolamento do reator (Electric: chapa/barra de alumínio).",
    "Capacitores por estágio (opcional)": "Force o capacitor (ex.: 3x25x525). Vazio = a plataforma escolhe.",
    "Transformador (kVA)": "Potência do trafo que alimenta a barra – entra na ressonância e nas perdas.",
    "Impedância do transformador (%)": "Z% de placa do trafo (típico 5–6 %).",
    "Scc da rede em MT (MVA)": "Potência de curto na MT (concessionária ou estudo de proteção).",
    "Verificação independente + análise avançada dos reatores (NGSolve, ~2–3 min por reator)": "Confere o projeto do reator com um "
        "segundo motor de elementos finitos. Recomendado antes de mandar ao fornecedor.",
    # ---- ajuste manual (senoidal)
    "↺ Voltar para a solução automática": "Descarta os ajustes e volta ao que a plataforma calculou.",
    "Frequência de chaveamento (kHz)": "fs usada na ressimulação.",
    "Definir indutância por": "Informe o indutor por uk % ou direto em µH.",
    "uk (%) @ rede, In": "Queda de tensão no indutor na corrente nominal (típico 3–5 %).",
    "L1 (µH/fase)": "Indutância do indutor do lado do inversor.", "L2 (µH/fase)": "Indutância do indutor do lado do motor (LCL).",
    "Topologia LCL (indutor L2 no lado do motor)": "Liga a topologia LCL.",
    "Capacitor": "Capacitor do catálogo usado no filtro.", "Fabricante": "Fabricante do capacitor.", "Linha": "Série/linha do capacitor.",
    "µF": "Capacitância de cada unidade.", "Imax RMS (A, 0 = 1,3·In)": "Corrente máxima do capacitor. 0 = 1,3 × nominal.",
    "Preço (R$)": "Preço unitário para o custo.", "Fechamento": "Estrela ou triângulo dos capacitores.",
    "Ressonância desejada (Hz)": "Frequência de corte do filtro LC.", "Capacitores por ramo": "Unidades em paralelo por fase.",
    "Amortecimento": "Resistor de amortecimento (Rd) para não amplificar na ressonância.",
    "Q desejado (2 = muito amortecido, 10 = leve)": "Fator de qualidade do filtro.",
    "R por ramo (Ω)": "Resistência série por ramo.", "Rd por ramo (Ω)": "Resistor de amortecimento por ramo.",
    "▶ Ressimular": "Roda a simulação com os valores atuais (rápido).",
    "📦 Gerar pacote completo com esta configuração": "Gera todos os documentos com a configuração ajustada.",
    "Comparar topologias": "Simula as topologias lado a lado.",
    "Abrir projeto": "Carrega um projeto já gerado para ajuste.",
    "Ponto de operação": "Frequência/carga para abrir no PlotXY/ATPDraw.",
    # ---- conferência
    "Componente": "Qual componente da proposta do fornecedor conferir.",
    "Carregar a planilha preenchida (.xlsx)": "Planilha de conferência devolvida pelo fornecedor.",
    "Carregar resultado_femm_FSEN.csv": "Resultado do FEMM rodado pelo script gerado pela plataforma (verificação independente).",
    "Projeto": "Projeto já gerado (mais recente primeiro).",
    # ---- complementos (conferidos por validacao/verificar_ajuda.py)
    "Modelo": "Nome do modelo da IA para este provedor. Deixe o padrão, a menos que o suporte indique outro.",
    "Carregar exemplo A&W 293 A": "Preenche um pedido real de exemplo (A&W, 293 A) para treinar ou testar a plataforma.",
    "Avaliar somente": "Limita a otimização às topologias marcadas (vazio = todas).",
    "Capacitores a considerar / FORÇAR capacitor do estoque (vazio = todos)": "Restringe a escolha a estes capacitores – use para aproveitar estoque.",
    "Ligação do banco de capacitores": "Estrela ou triângulo; vazio = a plataforma avalia as duas.",
    "Perda de inserção máxima admitida @ f máx (%) – queda real de tensão na saída": "Queda de tensão máxima que o filtro pode causar "
        "na maior frequência de saída (típico 3–5 %). Mais folga = indutor maior e melhor filtragem.",
    "Usar a corrente informada pelo cliente (desmarcado = a Electric define pela carga: motor × FS + capacitores + cabo + ripple, "
    "margem 10 %; o ferro vai pela corrente do inversor)": "Marcado: usa a corrente do pedido. Desmarcado (padrão Electric): calcula "
        "pela carga real; o núcleo continua dimensionado pela corrente do inversor.",
    "Construção do indutor (projeto de referência por elementos finitos)": "Tipo construtivo do indutor de referência mandado ao fornecedor.",
    "Condutor do enrolamento (construção com 2 entreferros)": "Fio, barra ou chapa – muda perdas e temperatura.",
    "Verificação independente + análise avançada do indutor (NGSolve 2D/3D, térmico; +4 a 8 min)": "Confere o indutor com um segundo "
        "motor de elementos finitos e análise térmica. Recomendado antes de enviar ao fornecedor.",
    "Estudo 1 / 2 / 3 camadas da bobina (+2 a 4 min)": "Compara bobinas de 1, 2 e 3 camadas (perdas × custo × temperatura).",
    "➕ Adicionar esta pasta à lista": "Inclui a pasta escolhida na lista de pastas a importar para o histórico.",
    "Pastas a importar": "Pastas de projetos antigos que alimentam o histórico de clientes.",
    "Exportar planilha de clientes": "Gera Clientes_Fornecidos.xlsx com tudo o que já foi fornecido.",
    "Fornecedor": "Nome do fornecedor da cotação.",
    "Energia do indutor (J) – ver memorial": "Energia armazenada ½·L·I² do indutor (está no memorial) – base para comparar preços.",
    "Salvar cotação": "Guarda a cotação no histórico para calibrar custos futuros.",
    "catalogo.yaml": "Catálogo de componentes (capacitores, núcleos, preços). Edite com cuidado – vale para todos os projetos.",
    "Salvar catálogo": "Grava o catálogo editado.",
    "Nova melhoria / pedido": "Anote uma melhoria ou problema – vai para a lista do desenvolvedor (MELHORIAS.md).",
    "Anexos: pedido, unifilar, placa do trafo, fotos, relatório de QEE, medições (xlsx, csv, txt, pdf, docx, imagens)": "Arraste tudo "
        "o que tiver do cliente. Relatórios de QEE e exportações do Dranview/Fluke são lidos pela IA (médias, P95, máximos).",
    "Gerar projeto completo (reatores, desenhos, CAD, memorial, planilhas ESTAGIO, especificações, ET painel, proposta)": "Gera o "
        "pacote inteiro na pasta de projetos: reatores por elementos finitos, esquema elétrico, layout do painel, plaquetas, DE/PARA, "
        "memorial, especificações para Cootrans/montadora e proposta.",
    "Definir por": "Escolha como definir o capacitor: pela ressonância desejada ou pelo número de unidades.",
    "Definir": "Escolha como definir o amortecimento: pelo Q desejado ou pelo valor do resistor.",
    "Capacitores Cd por ramo (mesmo tipo)": "Capacitores do ramo de amortecimento (em série com Rd).",
    "Rd": "Resistor de amortecimento: calcular automaticamente ou informar.",
    "Carregar no ajuste manual": "Topologia da comparação a levar para o ajuste manual.",
    "Carregar esta topologia": "Leva a topologia escolhida para o ajuste manual.",
    "fs mínima avaliada (kHz)": "Menor frequência de chaveamento considerada nos critérios de projeto.",
    "fs máxima avaliada (kHz)": "Maior frequência de chaveamento considerada nos critérios de projeto.",
    "Salvar critérios": "Grava os critérios de projeto (valem para os próximos projetos).",
    "Onde procurar": "Na pasta de projetos padrão ou em outra pasta.",
    "Projeto (mais recente primeiro)": "Projeto a abrir.",
    "🖥️ Abrir este ponto no PlotXY (ATP + Python) e no ATPDraw": "Gera os arquivos do ponto escolhido para conferir no ATP. "
        "Os programas não são abertos automaticamente – abra-os você.",
    "🌙 Fundo escuro": "Deixa a tela com fundo escuro. O padrão é fundo branco; a escolha fica lembrada neste computador.",
    "Navegar": "Liga a navegação por pastas para escolher sem digitar o caminho.",
    "Entrar em": "Subpasta para entrar.",
    "…ou unidade": "Troca de unidade/drive (C:, G: …).",
    # v1.37.0 – projeto compacto do painel (banco/filtro)
    "Largura máxima (mm, 0 = livre)": "Espaço disponível na sala. 0 = sem limite (o motor procura o menor gabinete até 3200 mm).",
    "Altura máxima (mm)": "Alturas de gabinete de mercado: 2000 (AGCO) ou 2200 (TECHNIP, mais espaço vertical).",
    "Profundidade máxima (mm)": "Frente/trás (reatores atrás da placa, capacitores na frente): no máximo 800 mm.",
    "Aceita corpo único 1000/1200 mm (2 portas)": "Sim: gabinete inteiro de até 1200 mm com 2 portas (AGCO 300 kvar). "
        "Não: só colunas de 600/800 mm, uma porta por coluna.",
    "Exaustores": "No teto (AGCO) libera ~130 mm de altura atrás para os reatores; na porta traseira o ventilador fica no alto da porta.",
    "Fileiras de latas na profundidade": "AGCO: 2 fileiras de latas na frente da placa. Só é usado se couber até a porta.",
    "Código da lata padrão (opcional)": "Ex.: Epcos B32344E4152A080 (18 kvar 480 V, Ø85 × 273 mm, AGCO). Precisa estar no catálogo "
        "de dimensões; vazio = automático pela marca.",
    "Ligação do transformador": "Ligação da placa do transformador. Δ-Y aterrado é a usual em distribuição industrial. Só vale com o componente pronto do ATP.",
    "Tensão da média tensão (V)": "Tensão de linha do lado de alta, pela placa (ex.: 13.800 ou 23.100 V).",
    "Corrente a vazio (%) – 0 = premissa": "Corrente a vazio do ensaio ou da placa. Zero usa 1,3 % (PREMISSA).",
    "Perdas a vazio por trafo (W) – 0 = premissa": "Perdas no ferro de cada transformador, do ensaio de rotina. Zero usa 1,55 W/kVA (PREMISSA).",
    "Capacitância alta-baixa do trafo (nF)": "Capacitância total entre os enrolamentos de alta e baixa, do ensaio de fator de potência do isolamento. 1 nF é PREMISSA.",
    "Capacitância do barramento e disjuntores (nF por fase)": "Soma do barramento e dos disjuntores do QGBT, por fase à terra. 1 nF é PREMISSA de ordem de grandeza.",
    "Módulos em paralelo": "Um a um: cada módulo com ponte, filtro de saída e controle próprios, como no campo. Equivalente: um conversor só; no IGBT esse dá resultado melhor que o real.",
    "Amortecimento ativo por módulo de 150 A (S)": "Resistor virtual que o controle cria para não ressonar com a rede. O fabricante não publica o método: 0,25 S é PREMISSA.",
    "Taxa de compensação – 0 = automático": "Parte da corrente harmônica que o filtro tenta compensar. Automático: 0,95 com módulos IGBT independentes, 1 nos demais (PREMISSA).",
}

# ------------------------------------------------------------------------------------------------ 2. passo a passo
GUIAS = {
    "senoidal": ["Escolha **Filtro senoidal** em Tipo de filtro.",
                 "Cole o e-mail e arraste os anexos → **🔎 Ler solicitação**.",
                 "Confira os campos (tensão, corrente, cabo, motor). Campo com dúvida? Passe o mouse no **?**.",
                 "Clique **⚙️ Dimensionar, simular e gerar** e aguarde (alguns minutos).",
                 "Abra a pasta do projeto: 02_Cliente (proposta/memorial), 03_Fornecedores (indutor, montadora), 05_Desenhos.",
                 "Quer mudar algo? Menu → **Ajuste manual e ressimulação**."],
    "dessintonizado": ["Escolha **Banco de capacitores dessintonizado** em Tipo de filtro.",
                       "Opcional: em *Medição (QEE) e estudo de proteção*, aponte as pastas e a barra do filtro.",
                       "Cole o pedido do cliente → **🔎 Ler solicitação e medições**.",
                       "Leia a **justificativa** e as **lacunas** (o que faltou e qual premissa foi usada).",
                       "Escolha o montante: **reativo medido** ou **com folga Electric** (crescimento, perdas do trafo, N-1/N-2).",
                       "Confira estágios, tensão, FD e trafo → gere o pacote.",
                       "Confira 04_Montadora/1_Cotacao_Montagem: ET do painel, esquema, layout, plaquetas, DE/PARA."],
    "sintonizado": ["Escolha **Filtro harmônico sintonizado** em Tipo de filtro.",
                    "Carregue a medição (harmônicas de corrente por ordem são essenciais).",
                    "**🔎 Ler solicitação e medições** → confira as ordens dos ramos (5ª/7ª/11ª) e o Nr.",
                    "Escolha o montante (medido ou com folga) e confira o trafo e o Scc (ressonância).",
                    "Gere o pacote e confira as especificações dos reatores e o painel."],
    "ativo": ["Escolha **Filtro ativo – AHF / SVG** em Tipo de filtro (v1.41.1: AHF e SVG numa opção só).",
              "Abra **📎 Solicitação e medições**: cole o e-mail e solte TODOS os arquivos recebidos (medição xlsx/csv, relatório "
              "de QEE em PDF, unifilar, placa do trafo, fotos) ou escolha a medição da Plataforma de Estudos → **🔎 Ler**. A "
              "plataforma preenche carga, harmônicas, desequilíbrio, rede e funções; confira as lacunas.",
              "Em **Funções do equipamento** marque o que ele deve fazer: harmônicas, fator de potência e/ou desequilíbrio. "
              "Com harmônicas usa módulos AHF (que também corrigem FP e desequilíbrio); sem harmônicas usa SVG. A corrente é "
              "√(Ih² + Iq² + Id²) × margem.",
              "Com duas ou mais funções escolha a **Composição dos módulos** (automática compara 'tudo no AHF' com 'AHF + SVG') "
              "e a **Prioridade quando faltar capacidade** (recomendada: harmônicas primeiro). O resultado mostra a tabela das "
              "composições e o que cada função recebe num pico de carga.",
              "Confira o **catálogo do fabricante** (CoePower padrão, Sinexcel principal).",
              "Informe a rede e a carga (**medição** ou **estimativa**) e o objetivo → **Dimensionar**.",
              "Em **5. Instalação e operação** informe sala, ar externo, poeira e notches; confira os requisitos para o cliente.",
              "Veja a **Comparação entre fabricantes**, informe o cliente e clique **Gerar projeto completo**."],
    "ahf": ["Escolha **AHF – Filtro ativo de harmônicas** em Tipo de filtro (v1.38.0).",
            "Confira o **catálogo do fabricante** (revisão e data) – os módulos mudam sempre; atualize o YAML no Drive (CATALOGO_ATIVOS).",
            "Informe a rede (trafo kVA e Z %) e a carga: **medição** (P, FP, A por ordem) ou **estimativa** pela lista de cargas.",
            "Defina o objetivo: TDD (0 = IEEE 519 pela Isc/IL), FP alvo e margem → **Dimensionar**.",
            "Confira as conferências (banco sem reator na barra reprova).",
            "Em **4. Painel** escolha altura, profundidade máxima e ventilação; confira a prévia do painel e as verificações.",
            "Em **5. Instalação e operação** informe a sala (climatizada ou ventilada), o ar externo, a poeira e se há conversores a "
            "tiristor (notches): a plataforma dimensiona o ar-condicionado, testa a falha do ar e lista os requisitos para o cliente.",
            "Veja a **Comparação entre fabricantes** (mesmo pedido em todos os catálogos) e troque o fabricante se outro for melhor.",
            "Informe o cliente e clique **Gerar projeto completo**: memorial, painel PDF/DXF, unifilar, ET da montadora, e-mail ao "
            "fabricante e proposta."],
    "svg": ["Escolha **SVG – Compensador estático de reativos** em Tipo de filtro (v1.38.0).",
            "Confira o catálogo do fabricante (revisão e data).",
            "Informe a rede e a carga (P e FP medidos no pior caso) e o FP alvo → **Dimensionar**.",
            "Bancos de capacitores que continuam na barra entram na tabela (sem reator reprova).",
            "Escolha montagem (rack em painel ou parede) e os limites do painel; confira a prévia.",
            "Informe o cliente e clique **Gerar projeto completo** (memorial, desenhos, ET, e-mail ao fabricante e proposta)."],
}


def guia(tipo):
    return GUIAS.get(tipo, GUIAS["senoidal"])


# ------------------------------------------------------------------------------------------------ instalação das dicas
_WIDGETS = ("number_input", "text_input", "text_area", "selectbox", "radio", "checkbox", "file_uploader", "slider",
            "multiselect", "button", "toggle", "date_input", "select_slider", "download_button")


def instalar_dicas():
    """Coloca a dica de DICAS em todo widget sem help= (st.* e colunas/sidebar/expander). Idempotente.
    Também passa a registrar todo st.error/st.exception para o assistente explicar."""
    import streamlit as st
    from streamlit.delta_generator import DeltaGenerator
    if getattr(DeltaGenerator, "_fsen_ajuda", False):
        return
    for nome in _WIDGETS:
        orig = getattr(DeltaGenerator, nome, None)
        if orig is None:
            continue

        def emb(orig=orig):
            def f(self, label=None, *a, **k):
                if not k.get("help") and isinstance(label, str):
                    d = DICAS.get(label.strip())
                    if d:
                        k["help"] = d
                return orig(self, label, *a, **k)
            f.__name__ = orig.__name__
            f.__doc__ = orig.__doc__
            return f
        setattr(DeltaGenerator, nome, emb())
    for nome in ("error", "exception"):
        orig = getattr(DeltaGenerator, nome)

        def emb_e(orig=orig, nome=nome):
            def f(self, body, *a, **k):
                try:
                    registrar_erro(body if isinstance(body, BaseException) else str(body), tela=st.session_state.get("ajuda_tela", ""))
                except Exception:
                    pass
                return orig(self, body, *a, **k)
            return f
        setattr(DeltaGenerator, nome, emb_e())
    DeltaGenerator._fsen_ajuda = True


# ------------------------------------------------------------------------------------------------ erros
def registrar_erro(erro, tela="", contexto=None):
    """Guarda o erro (texto ou exceção com traceback) para o assistente e para o desenvolvedor."""
    import streamlit as st
    if isinstance(erro, BaseException):
        txt = "".join(traceback.format_exception(type(erro), erro, erro.__traceback__))[-4000:]
    else:
        txt = str(erro)[:4000]
    reg = dict(quando=f"{_dt.datetime.now():%Y-%m-%d %H:%M:%S}", tela=tela, erro=txt, contexto=contexto or {})
    try:
        st.session_state["ajuda_ultimo_erro"] = reg
    except Exception:
        pass
    try:
        os.makedirs(PASTA, exist_ok=True)
        with open(ARQ_ERROS, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(reg, ensure_ascii=False, default=str) + "\n")
    except OSError:
        pass
    return reg


# ------------------------------------------------------------------------------------------------ 3. assistente
INSTRUCAO = """Você é o assistente de ajuda da Plataforma FSEN da Electric Service (projeto de filtros senoidais, bancos de
capacitores dessintonizados e filtros harmônicos sintonizados). Quem pergunta é um engenheiro/colega usando a plataforma pela
primeira vez. Responda em português, curto e prático (no máximo ~10 linhas): diga ONDE clicar/preencher (nome exato do campo ou
botão), o que o valor significa e qual o padrão Electric. Se a pergunta for sobre um resultado (ex.: por que deu X kvar), explique
usando a justificativa/log do contexto. Se for um erro, diga a causa provável em linguagem simples e o que fazer agora; se for
falha de programa, diga para enviar ao desenvolvedor o arquivo ~/.fsen/erros.log. Não invente campos que não existem na lista."""


def _base_conhecimento(tipo):
    partes = ["CAMPOS DA TELA E O QUE FAZEM:\n" + "\n".join(f"- {k}: {v}" for k, v in DICAS.items()),
              "PASSO A PASSO DESTA TELA:\n" + "\n".join(f"{i + 1}. {p}" for i, p in enumerate(guia(tipo)))]
    try:
        ch = open(os.path.join(RAIZ, "CHANGELOG.md"), encoding="utf-8").read()
        partes.append("ÚLTIMAS MUDANÇAS DA PLATAFORMA:\n" + ch[:6000])
    except OSError:
        pass
    return "\n\n".join(partes)


def _contexto_txt(ctx):
    linhas = []
    for k, v in (ctx or {}).items():
        s = json.dumps(v, ensure_ascii=False, default=str) if not isinstance(v, str) else v
        linhas.append(f"{k}: {s[:2500]}")
    return "\n".join(linhas)


def perguntar(pergunta, tipo="senoidal", contexto=None, provedor=None):
    """Resposta em texto livre, pela mesma IA da leitura de pedidos. Sem IA: responde com as dicas encontradas."""
    from .leitor_ia import config_ia, status_provedores, _claude_cli, carregar_chaves
    cfg = config_ia()
    provedor = provedor or cfg.get("provedor_padrao", "claude")
    prompt = (f"{INSTRUCAO}\n\n{_base_conhecimento(tipo)}\n\nCONTEXTO ATUAL DO USUÁRIO:\n{_contexto_txt(contexto)}\n\n"
              f"PERGUNTA: {pergunta}")
    resp = None
    try:
        if not status_provedores().get(provedor, {}).get("pronto"):
            raise RuntimeError("IA não configurada")
        pc = cfg["provedores"][provedor]
        if pc["tipo"] == "claude_code":
            import subprocess
            import tempfile
            exe = _claude_cli()
            cmd = [exe, "-p", "--output-format", "json", "--model", pc["modelo"]]
            r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, encoding="utf-8", timeout=180,
                               cwd=tempfile.gettempdir(), creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            resp = str(json.loads(r.stdout).get("result", "")).strip()
        elif pc["tipo"] == "anthropic":
            import anthropic
            carregar_chaves()
            cli = anthropic.Anthropic(api_key=os.environ.get(pc.get("env_chave") or "ANTHROPIC_API_KEY"))
            m = cli.messages.create(model=pc["modelo"], max_tokens=1500, messages=[{"role": "user", "content": prompt}])
            resp = "".join(getattr(b, "text", "") for b in m.content).strip()
        else:
            from openai import OpenAI
            env = pc.get("env_chave") or ""
            cli = OpenAI(base_url=pc["base_url"], api_key=os.environ.get(env, "") if env else "ollama")
            m = cli.chat.completions.create(model=pc["modelo"], temperature=0.2, messages=[{"role": "user", "content": prompt}])
            resp = m.choices[0].message.content.strip()
    except Exception as e:
        achados = [f"**{k}** – {v}" for k, v in DICAS.items()
                   if any(p in (k + " " + v).lower() for p in pergunta.lower().split() if len(p) > 3)][:5]
        resp = (f"(Assistente sem IA: {type(e).__name__}. Dicas relacionadas:)\n\n" + "\n\n".join(achados)) if achados else \
               f"Assistente sem IA ({type(e).__name__}: {str(e)[:120]}). Passe o mouse no **?** dos campos ou veja o passo a passo acima."
    try:
        os.makedirs(PASTA, exist_ok=True)
        with open(ARQ_HIST, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(dict(quando=f"{_dt.datetime.now():%Y-%m-%d %H:%M}", tipo=tipo, pergunta=pergunta,
                                     resposta=resp[:3000]), ensure_ascii=False) + "\n")
    except OSError:
        pass
    return resp


def novidades(max_chars=900):
    """Primeira seção do CHANGELOG (versão atual) – aparece na ajuda para os colegas saberem o que mudou."""
    try:
        ch = open(os.path.join(RAIZ, "CHANGELOG.md"), encoding="utf-8").read()
        i = ch.index("## v")
        j = ch.find("\n## v", i + 4)
        sec = ch[i:j if j > 0 else None].strip().replace("## ", "**", 1)
        sec = sec.replace("\n", "**\n", 1) if sec.startswith("**") else sec
        return sec[:max_chars] + ("…" if len(sec) > max_chars else "")
    except (OSError, ValueError):
        return ""


CSS_ESCURO = """<style>
.stApp, [data-testid="stHeader"] {background:#0e1117 !important; color:#e6e6e6 !important;}
[data-testid="stSidebar"] > div:first-child {background:#161a23 !important;}
.stApp p, .stApp span, .stApp label, .stApp li, .stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp div[data-testid="stMarkdownContainer"],
[data-testid="stSidebar"] * {color:#e6e6e6 !important;}
.stApp input, .stApp textarea, .stApp [data-baseweb="select"] > div, .stApp [data-baseweb="input"] > div,
.stApp [data-testid="stFileUploaderDropzone"], .stApp [data-testid="stExpander"] details {background:#1f2430 !important; color:#e6e6e6 !important; border-color:#3a4150 !important;}
.stApp [data-baseweb="popover"] *, div[data-testid="stPopoverBody"] {background:#1f2430 !important; color:#e6e6e6 !important;}
.stApp details summary, .stApp [data-testid="stExpander"] summary {background:#1f2430 !important; color:#e6e6e6 !important;}
.stApp [data-testid="stAlert"], [data-testid="stSidebar"] [data-testid="stAlert"] {background:#262c38 !important;}
.stApp [data-testid="stAlert"] * {color:#e6e6e6 !important;}
.stApp button[kind="secondary"] {background:#262c38 !important; color:#e6e6e6 !important; border-color:#3a4150 !important;}
</style>"""


def _lembrado(chave, padrao=None):
    try:
        from seletor import lembrado
        return lembrado(chave, padrao)
    except Exception:
        return padrao


def _lembrar(chave, valor):
    try:
        from seletor import lembrado, lembrar
        if lembrado(chave, None) != valor:
            lembrar(chave, valor)
    except Exception:
        pass


PACOTES = ("streamlit", "numpy", "scipy", "pandas", "matplotlib", "openpyxl", "python-docx", "ezdxf", "pdfplumber", "pypdf",
           "cadquery", "ngsolve", "netgen-mesher", "anthropic", "openai", "pywebview", "playwright")


def versoes_software():
    """Programas e bibliotecas que a plataforma usa neste computador, com a versão instalada (para o 'Sobre')."""
    import platform
    import shutil
    import subprocess
    from importlib import metadata
    out = [("Plataforma FSEN", _versao_fsen()), ("Python", f"{platform.python_version()} ({platform.architecture()[0]})"),
           ("Sistema", f"{platform.system()} {platform.release()}")]
    for p in PACOTES:
        try:
            out.append((p, metadata.version(p)))
        except Exception:
            out.append((p, "não instalado"))
    try:
        exe = shutil.which("claude") or shutil.which("claude.cmd")
        v = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=15).stdout.strip() if exe else ""
        out.append(("Claude Code (IA pela assinatura)", v or "não encontrado"))
    except Exception:
        out.append(("Claude Code (IA pela assinatura)", "não encontrado"))
    try:
        from .atp import achar_tpbig
        out.append(("ATP (tpbig)", achar_tpbig() or "não encontrado"))
    except Exception:
        pass
    return out


def _versao_fsen():
    try:
        return json.load(open(os.path.join(RAIZ, "versao_plataforma.json"), encoding="utf-8")).get("versao", "?")
    except Exception:
        return "?"


def sobre():
    """Bloco discreto no fim da barra lateral: versões de tudo o que a plataforma usa."""
    import streamlit as st
    with st.sidebar.expander("ℹ️ Sobre / versões dos programas"):
        if "ajuda_versoes" not in st.session_state:
            st.session_state["ajuda_versoes"] = versoes_software()
        st.markdown("\n".join(f"- **{n}**: {v}" for n, v in st.session_state["ajuda_versoes"]))
        st.caption("Python recomendado: 3.12 ou 3.13 (Anaconda). Versões muito novas (ex.: 3.15) às vezes ainda não têm "
                   "bibliotecas como NGSolve/onnxruntime/pythonnet.")


def painel(tipo, contexto=None, provedor=None):
    """Bloco da barra lateral: passo a passo + pergunta ao assistente + explicar o último erro."""
    import streamlit as st
    st.session_state["ajuda_tela"] = tipo
    # v1.18.2: botão grande no TOPO da tela (canto direito) – na barra lateral ficava escondido lá embaixo
    _, cesc, cdir = st.columns([8, 2, 2])
    escuro = cesc.toggle("🌙 Fundo escuro", key="tema_escuro", value=_lembrado("tema_escuro", False),
                         help="Fundo escuro. O padrão é fundo branco; a escolha fica lembrada neste computador.")
    _lembrar("tema_escuro", escuro)
    if escuro:
        st.markdown(CSS_ESCURO, unsafe_allow_html=True)
    pop = cdir.popover("🛟 Ajuda", use_container_width=True, help="Passo a passo desta tela, novidades da versão e assistente com IA")
    st.sidebar.info("🛟 **Ajuda**: botão no canto superior direito da tela (passo a passo, assistente, explicar erros).")
    with pop:
        q = st.text_input("Pergunte ao assistente", key="ajuda_q", placeholder="ex.: por que deu 400 kvar? o que é FD?",
                          help="Pergunta livre. O assistente sabe em que tela você está, o que preencheu e o último log/erro.")
        ctx = dict(contexto or {})
        err = st.session_state.get("ajuda_ultimo_erro")
        if err:
            ctx["ultimo_erro"] = err
        c1, c2 = st.columns(2)
        if c1.button("Perguntar", key="ajuda_btn", disabled=not q):
            with st.spinner("Pensando…"):
                st.session_state["ajuda_resp"] = perguntar(q, tipo, ctx, provedor)
            st.session_state["ajuda_aberta"] = True
        if err and c2.button("Explicar este erro", key="ajuda_err", help="Explica o último erro mostrado na tela e o que fazer."):
            with st.spinner("Analisando o erro…"):
                st.session_state["ajuda_resp"] = perguntar("Explique o último erro e o que eu faço agora.", tipo, ctx, provedor)
            st.session_state["ajuda_aberta"] = True
        if st.session_state.get("ajuda_resp"):
            st.info(st.session_state["ajuda_resp"])
        if err:
            st.caption(f"Último erro ({err['quando']}) registrado em {ARQ_ERROS} – envie ao desenvolvedor se não resolver.")
        st.markdown("**O que fazer nesta tela**")
        st.markdown("\n".join(f"{i + 1}. {p}" for i, p in enumerate(guia(tipo))))
        st.caption("Passe o mouse no **?** ao lado de cada campo para ver o que ele faz.")
        nov = novidades()
        if nov:
            with st.expander("Novidades desta versão"):
                st.markdown(nov)
