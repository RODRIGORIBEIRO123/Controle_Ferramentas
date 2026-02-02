import streamlit as st
import pandas as pd
from datetime import datetime
from streamlit_gsheets import GSheetsConnection

# --- Configuração da Página ---
st.set_page_config(page_title="SIARCON - Ativos", layout="wide")

st.title("🛠️ SIARCON - Controle de Ferramentas")

# --- Conexão com Google Sheets ---
# A conexão busca as credenciais nos "Secrets" do Streamlit Cloud
conn = st.connection("gsheets", type=GSheetsConnection)

# Função para carregar dados (com cache curto para atualizar rápido)
def carregar_dados():
    # Lê a aba 'Inventario' da planilha
    df = conn.read(worksheet="Inventario", usecols=[0, 1, 2, 3, 4], ttl=5)
    # Garante que as colunas existam caso a planilha esteja vazia
    if df.empty:
        return pd.DataFrame(columns=['ID', 'Equipamento', 'Status', 'Responsavel', 'Data_Movimentacao'])
    return df.dropna(how='all')

# Função para Salvar no Google Sheets
def salvar_dados(df):
    conn.update(worksheet="Inventario", data=df)
    st.cache_data.clear() # Limpa o cache para forçar recarregamento

# Carrega os dados iniciais
df_inventario = carregar_dados()

# --- Abas do Sistema ---
tab1, tab2 = st.tabs(["📝 Movimentação", "🔎 Pente Fino (Quinta-feira)"])

# --- ABA 1: MOVIMENTAÇÃO ---
with tab1:
    st.subheader("Registrar Saída, Retorno ou Transferência")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        # Seleção do Equipamento
        lista_equips = df_inventario['Equipamento'].unique().tolist() if not df_inventario.empty else []
        equip_selecionado = st.selectbox("Selecione o Equipamento", lista_equips)
        
        # Mostra status atual
        if equip_selecionado:
            item_atual = df_inventario[df_inventario['Equipamento'] == equip_selecionado].iloc[0]
            st.info(f"Status: **{item_atual['Status']}** | Com: **{item_atual['Responsavel']}**")
        else:
            item_atual = None

    with col2:
        # Define ação baseado no status atual
        opcoes_acao = []
        if item_atual is not None:
            if item_atual['Status'] == 'Disponivel':
                opcoes_acao = ["Retirada"]
            else:
                opcoes_acao = ["Devolução", "Transferência"]
        
        acao = st.selectbox("Ação", opcoes_acao)

    with col3:
        novo_responsavel = st.text_input("Nome do Responsável / Destinatário")

    # Botão de Processar
    if st.button("Confirmar Movimentação", type="primary"):
        if not equip_selecionado:
            st.error("Selecione um equipamento.")
        elif acao != "Devolução" and not novo_responsavel:
            st.error("Digite o nome do responsável.")
        else:
            # Lógica de Atualização
            idx = df_inventario[df_inventario['Equipamento'] == equip_selecionado].index[0]
            data_hora = datetime.now().strftime("%Y-%m-%d %H:%M")
            
            if acao == 'Retirada':
                df_inventario.at[idx, 'Status'] = 'Em Uso'
                df_inventario.at[idx, 'Responsavel'] = novo_responsavel
                df_inventario.at[idx, 'Data_Movimentacao'] = data_hora
                
            elif acao == 'Devolução':
                df_inventario.at[idx, 'Status'] = 'Disponivel'
                df_inventario.at[idx, 'Responsavel'] = 'Almoxarifado'
                df_inventario.at[idx, 'Data_Movimentacao'] = data_hora
                
            elif acao == 'Transferência':
                df_inventario.at[idx, 'Status'] = 'Em Uso'
                df_inventario.at[idx, 'Responsavel'] = novo_responsavel
                df_inventario.at[idx, 'Data_Movimentacao'] = data_hora

            # Salva na nuvem
            salvar_dados(df_inventario)
            st.success(f"{acao} registrada com sucesso!")
            st.rerun()

# --- ABA 2: PENTE FINO (Auditoria) ---
with tab2:
    st.subheader("Equipamentos Fora do Almoxarifado")
    st.markdown("*Use esta lista toda quinta-feira para cobrar as devoluções.*")
    
    # Filtra apenas o que não está 'Disponivel'
    filtro_pendentes = df_inventario[df_inventario['Status'] != 'Disponivel']
    
    st.dataframe(
        filtro_pendentes[['Equipamento', 'Responsavel', 'Data_Movimentacao']], 
        use_container_width=True,
        hide_index=True
    )
    
    if filtro_pendentes.empty:
        st.balloons()
        st.success("Tudo 100%! Todo o material está no almoxarifado.")
