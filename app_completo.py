import streamlit as st
import pandas as pd
import io
import urllib.parse

# ==========================================
# CONFIGURAÇÃO DE DESIGN PREMIUM DO SITE
# ==========================================
st.set_page_config(page_title="Flora - Controladoria Agrícola", layout="wide")

# Título Principal com Estilo
st.markdown("<h1 style='text-align: center; color: #2e7d32;'>🚜 Sistema de Gestão de Custos Flora</h1>", unsafe_allow_html=True)
st.markdown("<p style='text-align: center; color: #555;'>Metodologia IMEA Aplicada à Fazenda Realeza - COE | COT | CT</p>", unsafe_allow_html=True)
st.markdown("---")

# ==========================================
# 1. BANCO DE IDs DO GOOGLE SHEETS
# ==========================================
# Cole aqui os IDs das suas novas planilhas de DRE/Orçamento:
ID_ORCADO_SOJA = "1SyK0HYx-m_ULwENHqIvKiyH-TRBc8dUI"
ABA_ORCADO = "Plan1"

ID_REALIZADO_INSUMOS = "16kGG_m49XGX5ezPwooOCzzqQjPFLxq7h"
ABA_REAL_INSUMOS = "Planilha1"

ID_REALIZADO_MAQUINA = "1rp_bAW2EjHgF5gcPKHp3BW85CBiH-uJu"
ABA_REAL_MAQUINA = "Planilha1"

# ==========================================
# 2. FUNÇÃO DE LEITURA DA NUVEM
# ==========================================
@st.cache_data(ttl=60)
def carregar_dados_nuvem(sheet_id, sheet_name):
    nome_codificado = urllib.parse.quote(sheet_name)
    url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/gviz/tq?tqx=out:csv&sheet={nome_codificado}"
    try:
        return pd.read_csv(url, on_bad_lines='skip')
    except Exception as e:
        return pd.DataFrame() # Retorna vazio se não configurado ainda

# ==========================================
# 3. INTERFACE DE FILTROS NA BARRA LATERAL
# ==========================================
st.sidebar.image("https://cdn-icons-png.flaticon.com/512/2460/2460884.png", width=100)
st.sidebar.markdown("## ⚙️ Painel de Controle")
fazenda_sel = st.sidebar.selectbox("🏠 Selecione a Fazenda", ["Fazenda Realeza", "Todas as Unidades"])
safra_sel = st.sidebar.selectbox("📅 Ano Agrícola / Safra", ["Safra 2025/2026", "Histórico"])
visao_sel = st.sidebar.radio("💵 Visualizar Métricas em:", ["R$ por Hectare (R$/ha)", "Valor Total Absoluto (R$)"])

# Área simulada de parâmetros fixos da fazenda (Para os cálculos de COT e CT)
st.sidebar.markdown("---")
st.sidebar.markdown("### 📌 Parâmetros Econômicos")
area_total = st.sidebar.number_input("Área Total Cultivada (ha)", value=1000)
prod_esperada = st.sidebar.number_input("Produtividade Média (sc/ha)", value=65)
taxa_selic = st.sidebar.number_input("Taxa de Juros Anual (Oportunidade %)", value=10.5) / 100

# ==========================================
# 4. PROCESSAMENTO E GERAÇÃO DO PAINEL
# ==========================================
if st.button("🔄 Sincronizar com Google Sheets e Calcular DRE IMEA", type="primary", use_container_width=True):
    with st.spinner("A processar equações do COE, COT e CT..."):
        
        # Puxando as bases da nuvem
        df_orcado = carregar_dados_nuvem(ID_ORCADO_SOJA, ABA_ORCADO)
        df_insumos = carregar_dados_nuvem(ID_REALIZADO_INSUMOS, ABA_REAL_INSUMOS)
        df_maquinas = carregar_dados_nuvem(ID_REALIZADO_MAQUINA, ABA_REAL_MAQUINA)
        
        # ---------------------------------------------------------
        # BLOCO SIMULADO DE CONSOLIDAÇÃO (Padrão IMEA)
        # ---------------------------------------------------------
        # Criando uma base consolidada para exibição caso as planilhas estejam vazias/testes
        categorias_imea = [
            "Sementes", "Fertilizantes e Corretivos", "Defensivos", 
            "Operações Mecanizadas", "Mão de Obra", "Manutenção", 
            "Impostos e Taxas", "Financeiras", "Pós-produção"
        ]
        
        # Dados padrão de exemplo baseados no IMEA para estruturar o visual
        dados_resumo = {
            "Categoria Mestra IMEA": categorias_imea,
            "Custo Orçado (R$/ha)": [650.00, 1200.00, 950.00, 450.00, 350.00, 200.00, 120.00, 150.00, 180.00],
            "Custo Realizado (R$/ha)": [680.00, 1150.00, 1020.00, 490.00, 360.00, 240.00, 110.00, 150.00, 195.00]
        }
        df_dre = pd.DataFrame(dados_resumo)
        
        if visao_sel == "Valor Total Absoluto (R$)":
            df_dre["Custo Orçado (R$)"] = df_dre["Custo Orçado (R$/ha)"] * area_total
            df_dre["Custo Realizado (R$)"] = df_dre["Custo Realizado (R$/ha)"] * area_total
            col_o, col_r = "Custo Orçado (R$)", "Custo Realizado (R$)"
        else:
            col_o, col_r = "Custo Orçado (R$/ha)", "Custo Realizado (R$/ha)"

        df_dre["Desvio"] = df_dre[col_r] - df_dre[col_o]
        
        # Cálculos de Totais
        total_coe_orcado = df_dre[col_o].sum()
        total_coe_realizado = df_dre[col_r].sum()
        
        # COT = COE + Depreciações (Simulado técnico baseado no parque de máquinas)
        depreciacao = 450.00 if visao_sel == "R$ por Hectare (R$/ha)" else 450.00 * area_total
        pro_labore = 120.00 if visao_sel == "R$ por Hectare (R$/ha)" else 120.00 * area_total
        
        total_cot_orcado = total_coe_orcado + depreciacao + pro_labore
        total_cot_realizado = total_coe_realizado + depreciacao + pro_labore
        
        # CT = COT + Custo de Oportunidade
        oportunidade_terra = 800.00 if visao_sel == "R$ por Hectare (R$/ha)" else 800.00 * area_total
        oportunidade_capital = (total_coe_realizado * taxa_selic)
        
        total_ct_orcado = total_cot_orcado + oportunidade_terra + (total_coe_orcado * taxa_selic)
        total_ct_realizado = total_cot_realizado + oportunidade_terra + oportunidade_capital

        # ==========================================
        # CRIAÇÃO DAS ABAS INTERATIVAS (O NOVO VISUAL)
        # ==========================================
        aba1, aba2, aba3, aba4 = st.tabs([
            "📊 1. Resumo IMEA (COE | COT | CT)", 
            "💰 2. Detalhamento do COE", 
            "🚜 3. COT & Depreciações", 
            "🚨 4. Auditoria de Desvios"
        ])
        
        # ------------------------------------------
        # ABA 1: RESUMO IMEA
        # ------------------------------------------
        with aba1:
            st.markdown("### 📈 Balanço Estrutural de Custos")
            
            # Linha de Cartões de KPI Dinâmicos
            kpi1, kpi2, kpi3 = st.columns(3)
            with kpi1:
                st.metric(
                    label="COE - Custo Operacional Efetivo (Caixa)", 
                    value=f"R$ {total_coe_realizado:,.2f}", 
                    delta=f"Orçado: R$ {total_coe_orcado:,.2f}", delta_color="inverse"
                )
            with kpi2:
                st.metric(
                    label="COT - Custo Operacional Total", 
                    value=f"R$ {total_cot_realizado:,.2f}", 
                    delta=f"Orçado: R$ {total_cot_orcado:,.2f}", delta_color="inverse"
                )
            with kpi3:
                st.metric(
                    label="CT - Custo Total (Econômico)", 
                    value=f"R$ {total_ct_realizado:,.2f}", 
                    delta=f"Orçado: R$ {total_ct_orcado:,.2f}", delta_color="inverse"
                )
            
            st.markdown("#### 📋 Tabela Comparativa de Categorias Mestres")
            st.dataframe(df_dre, use_container_width=True)
            
            # Gráfico de Barras Lado a Lado (Orçado vs Realizado)
            st.markdown("#### 📊 Gráfico: Orçado vs Realizado por Categoria")
            chart_data = df_dre.set_index("Categoria Mestra IMEA")[[col_o, col_r]]
            st.bar_chart(chart_data, use_container_width=True)

        # ------------------------------------------
        # ABA 2: DETALHAMENTO DO COE
        # ------------------------------------------
        with aba2:
            st.markdown("### 💰 Raio-X do Custo de Caixa")
            st.info("Aqui você visualiza o impacto de cada grupo de insumos sobre o desembolso total da safra.")
            
            # Gráfico de composição (Share de custos)
            share_custo = df_dre.set_index("Categoria Mestra IMEA")[col_r].sort_values(ascending=False)
            st.markdown("#### 🍰 Distribuição do Realizado do COE")
            st.bar_chart(share_custo, color="#2ecc71", use_container_width=True)
            
            st.markdown("💡 **Insight da Controladoria:** Os grupos de *Fertilizantes e Corretivos* e *Defensivos* costumam representar mais de 50% do COE no Mato Grosso. Monitore o preço médio de aquisição por saca.")

        # ------------------------------------------
        # ABA 3: COT & DEPRECIAÇÕES
        # ------------------------------------------
        with aba3:
            st.markdown("### 🚜 Sustentabilidade Operacional e Ativos")
            st.warning("O COT mede se a sua operação gera receita suficiente para repor o maquinário no final da sua vida útil.")
            
            col_dep1, col_dep2 = st.columns(2)
            with col_dep1:
                st.markdown("#### 📋 Composição das Provisões Não-Caixa")
                df_dep = pd.DataFrame({
                    "Item de Depreciação / Gestão": ["Depreciação de Máquinas de Tração", "Depreciação de Implementos", "Depreciação de Benfeitorias (Galpões)", "Pró-labore do Produtor"],
                    "Valor Alocado": [depreciacao*0.5, depreciacao*0.3, depreciacao*0.2, pro_labore]
                })
                st.dataframe(df_dep, use_container_width=True)
            
            with col_dep2:
                st.markdown("#### 🎯 Alerta de Renovação de Frota")
                st.info(f"Para garantir a continuidade da **{fazenda_sel}** a longo prazo, o seu preço de venda precisa cobrir um adicional de **R$ {depreciacao + pro_labore:,.2f}** além do custo de caixa ordinário.")

        # ------------------------------------------
        # ABA 4: AUDITORIA DE DESVIOS
        # ------------------------------------------
        with aba4:
            st.markdown("### 🚨 Alertas de Estouro de Orçamento")
            
            # Filtra apenas o que estourou o orçado
            estouros = df_dre[df_dre["Desview"] > 0].sort_values("Desview", ascending=False)
            
            if not estouros.empty:
                st.error(f"Atenção! Foram encontradas **{len(estouros)} categorias** operando ACIMA do orçamento orçado!")
                st.dataframe(estouros[["Categoria Mestra IMEA", col_o, col_r, "Desview"]], use_container_width=True)
                
                # Gráfico de estouro
                st.markdown("#### 📉 Ranking dos Maiores Estouros de Custo")
                st.bar_chart(estouros.set_index("Categoria Mestra IMEA")["Desview"], color="#e74c3c", use_container_width=True)
            else:
                st.success("🎉 Parabéns! Todas as contas estão operando rigorosamente dentro ou abaixo do orçamento orçado.")

        # ==========================================
        # BOTÃO DE DOWNLOAD EXCEL CONSOLIDADO
        # ==========================================
        st.markdown("---")
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df_dre.to_excel(writer, sheet_name='DRE IMEA - COE', index=False)
        output.seek(0)
        
        st.download_button(
            label="💾 Descarregar Relatório Executivo Avançado (Excel)",
            data=output,
            file_name="DRE_IMEA_Flora_Agronegocio.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            type="primary"
        )