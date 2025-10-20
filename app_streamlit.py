import streamlit as st
import matplotlib.pyplot as plt
from collections import deque
import json
import hashlib
from datetime import datetime

# --- CONFIGURAÇÕES VISUAIS ---
CORES_TIPO = {
    "FAZENDA": "#4CAF50",       # Verde
    "FABRICA": "#FFC107",       # Âmbar
    "CD": "#2196F3",            # Azul
    "SUPERMERCADO": "#F44336",  # Vermelho
}

CORES_STATUS = {
    "NORMAL": "#BDBDBD",        # Cinza
    "SELECIONADO": "#9C27B0",   # Roxo
    "CONTAMINADO": "#E91E63",   # Rosa choque
    "CAMINHO_ORIGEM": "#FF9800",# Laranja
}

# --- CONFIGURAÇÕES DE AUTENTICAÇÃO ---
# Em produção, use um sistema mais seguro
ADMIN_USER = "admin"
ADMIN_PASSWORD_HASH = hashlib.sha256("admin123".encode()).hexdigest()

#---------------------------------------------------
# CLASSES DE MODELO DE DADOS
#---------------------------------------------------

class Lote:
    """Representa um lote de produto."""
    def __init__(self, codigo, produto, data_producao):
        self.codigo = codigo
        self.produto = produto
        self.data_producao = data_producao

class Vertice:
    """Representa um nó (vértice) no grafo da supply chain."""
    def __init__(self, id, tipo, nome, pos):
        self.id = id
        self.tipo = tipo
        self.nome = nome
        self.pos = pos
        self.status = "NORMAL"
        self.lotes_produzidos = []  # Lista de lotes que este nó produziu/processou

class Aresta:
    """Representa uma conexão entre nós com informações de lotes."""
    def __init__(self, origem_id, destino_id, lotes=None):
        self.origem_id = origem_id
        self.destino_id = destino_id
        self.lotes = lotes if lotes else []  # Lista de códigos de lote que passaram por esta conexão

class Grafo:
    """Representa o grafo direcionado e gerencia suas operações."""
    def __init__(self):
        self.vertices = {}
        self.arestas = []  # Lista de objetos Aresta
        self.adjacencias = {}  # Para manter compatibilidade

    def adicionar_vertice(self, vertice):
        if vertice.id not in self.vertices:
            self.vertices[vertice.id] = vertice
            self.adjacencias[vertice.id] = []

    def remover_vertice(self, vertice_id):
        if vertice_id in self.vertices:
            del self.vertices[vertice_id]
            del self.adjacencias[vertice_id]
            # Remover arestas relacionadas
            self.arestas = [a for a in self.arestas 
                          if a.origem_id != vertice_id and a.destino_id != vertice_id]
            # Atualizar adjacências
            for adj_list in self.adjacencias.values():
                if vertice_id in adj_list:
                    adj_list.remove(vertice_id)

    def adicionar_aresta(self, de_id, para_id, lotes=None):
        if de_id in self.adjacencias:
            if para_id not in self.adjacencias[de_id]:
                self.adjacencias[de_id].append(para_id)
                aresta = Aresta(de_id, para_id, lotes)
                self.arestas.append(aresta)

    def remover_aresta(self, de_id, para_id):
        if de_id in self.adjacencias and para_id in self.adjacencias[de_id]:
            self.adjacencias[de_id].remove(para_id)
            self.arestas = [a for a in self.arestas 
                          if not (a.origem_id == de_id and a.destino_id == para_id)]

    def get_vertice(self, id):
        return self.vertices.get(id)

    def get_aresta(self, origem_id, destino_id):
        for aresta in self.arestas:
            if aresta.origem_id == origem_id and aresta.destino_id == destino_id:
                return aresta
        return None

    def resetar_status(self):
        for vertice in self.vertices.values():
            vertice.status = "NORMAL"

    def to_dict(self):
        """Serializa o grafo para dicionário."""
        return {
            'vertices': {
                id: {
                    'tipo': v.tipo,
                    'nome': v.nome,
                    'pos': v.pos,
                    'lotes': [{'codigo': l.codigo, 'produto': l.produto, 'data': l.data_producao} 
                             for l in v.lotes_produzidos]
                }
                for id, v in self.vertices.items()
            },
            'arestas': [
                {
                    'origem': a.origem_id,
                    'destino': a.destino_id,
                    'lotes': a.lotes
                }
                for a in self.arestas
            ]
        }

    @classmethod
    def from_dict(cls, data):
        """Deserializa o grafo de um dicionário."""
        grafo = cls()
        for id, v_data in data['vertices'].items():
            vertice = Vertice(id, v_data['tipo'], v_data['nome'], tuple(v_data['pos']))
            for lote_data in v_data.get('lotes', []):
                lote = Lote(lote_data['codigo'], lote_data['produto'], lote_data['data'])
                vertice.lotes_produzidos.append(lote)
            grafo.adicionar_vertice(vertice)
        
        for a_data in data['arestas']:
            grafo.adicionar_aresta(a_data['origem'], a_data['destino'], a_data.get('lotes', []))
        
        return grafo

#---------------------------------------------------
# ALGORITMOS DE BUSCA
#---------------------------------------------------

def bfs_com_lote(grafo, id_inicial, codigo_lote=None):
    """
    BFS que considera lotes específicos se fornecido.
    Retorna lista de IDs visitados na ordem.
    """
    fila = deque([id_inicial])
    visitados = {id_inicial}
    ordem_visita = [id_inicial]
    
    while fila:
        id_atual = fila.popleft()
        
        for vizinho_id in grafo.adjacencias.get(id_atual, []):
            if vizinho_id not in visitados:
                # Se código de lote foi fornecido, verificar se passa pela aresta
                if codigo_lote:
                    aresta = grafo.get_aresta(id_atual, vizinho_id)
                    if aresta and codigo_lote not in aresta.lotes:
                        continue  # Pular esta aresta se o lote não passou por ela
                
                visitados.add(vizinho_id)
                fila.append(vizinho_id)
                ordem_visita.append(vizinho_id)
    
    return ordem_visita

def inverter_grafo(grafo, codigo_lote=None):
    """Cria um grafo invertido, opcionalmente filtrando por lote."""
    grafo_invertido = Grafo()
    for vertice in grafo.vertices.values():
        novo_vertice = Vertice(vertice.id, vertice.tipo, vertice.nome, vertice.pos)
        novo_vertice.lotes_produzidos = vertice.lotes_produzidos.copy()
        grafo_invertido.adicionar_vertice(novo_vertice)
    
    for aresta in grafo.arestas:
        # Se código de lote foi fornecido, verificar se está na aresta
        if codigo_lote and codigo_lote not in aresta.lotes:
            continue
        grafo_invertido.adicionar_aresta(aresta.destino_id, aresta.origem_id, aresta.lotes)
    
    return grafo_invertido

def dfs_com_lote(grafo_invertido, id_inicial):
    """
    DFS no grafo invertido para encontrar origem.
    Retorna o primeiro caminho completo encontrado.
    """
    pilha = [(id_inicial, [id_inicial])]
    visitados = {id_inicial}
    
    while pilha:
        id_atual, caminho = pilha.pop()
        
        if not grafo_invertido.adjacencias.get(id_atual, []):
            return list(reversed(caminho))

        for vizinho_id in grafo_invertido.adjacencias.get(id_atual, []):
            if vizinho_id not in visitados:
                visitados.add(vizinho_id)
                novo_caminho = list(caminho)
                novo_caminho.append(vizinho_id)
                pilha.append((vizinho_id, novo_caminho))
    
    return [id_inicial]

#---------------------------------------------------
# VISUALIZAÇÃO
#---------------------------------------------------

def desenhar_grafo(grafo, destacar_nos=None, cor_destaque="CONTAMINADO", lote_filtro=None):
    """Desenha o grafo usando matplotlib."""
    fig, ax = plt.subplots(figsize=(14, 10))
    
    # Desenhar arestas
    for aresta in grafo.arestas:
        origem = grafo.get_vertice(aresta.origem_id)
        destino = grafo.get_vertice(aresta.destino_id)
        
        if not origem or not destino:
            continue
        
        # Se filtro de lote ativo, destacar apenas arestas relevantes
        cor_aresta = 'gray'
        alpha = 0.6
        largura = 2
        
        if lote_filtro and lote_filtro in aresta.lotes:
            cor_aresta = '#FF5722'
            alpha = 1.0
            largura = 3
        
        x_values = [origem.pos[0], destino.pos[0]]
        y_values = [origem.pos[1], destino.pos[1]]
        ax.plot(x_values, y_values, color=cor_aresta, linewidth=largura, alpha=alpha, zorder=1)
        
        # Adicionar seta
        dx = destino.pos[0] - origem.pos[0]
        dy = destino.pos[1] - origem.pos[1]
        ax.arrow(origem.pos[0] + 0.7*dx, origem.pos[1] + 0.7*dy, 
                0.15*dx, 0.15*dy, head_width=0.15, head_length=0.1, 
                fc=cor_aresta, ec=cor_aresta, alpha=alpha, zorder=1)
        
        # Mostrar lotes na aresta (se houver)
        if aresta.lotes and len(aresta.lotes) > 0:
            mid_x = (origem.pos[0] + destino.pos[0]) / 2
            mid_y = (origem.pos[1] + destino.pos[1]) / 2
            lotes_texto = ', '.join(aresta.lotes[:2])  # Mostrar até 2 lotes
            if len(aresta.lotes) > 2:
                lotes_texto += '...'
            ax.text(mid_x, mid_y, lotes_texto, fontsize=7, 
                   bbox=dict(boxstyle='round,pad=0.3', facecolor='yellow', alpha=0.5))
    
    # Desenhar nós
    for id, vertice in grafo.vertices.items():
        x, y = vertice.pos
        
        # Determinar cor do nó
        if destacar_nos and id in destacar_nos:
            cor = CORES_STATUS[cor_destaque]
        elif vertice.status != "NORMAL":
            cor = CORES_STATUS[vertice.status]
        else:
            cor = CORES_TIPO[vertice.tipo]
        
        # Desenhar círculo
        circle = plt.Circle((x, y), 0.3, color=cor, zorder=2, ec='black', linewidth=2)
        ax.add_patch(circle)
        
        # Adicionar texto do nome
        ax.text(x, y, vertice.nome, ha='center', va='center', 
               fontsize=8, fontweight='bold', zorder=3)
        
        # Mostrar quantidade de lotes
        if len(vertice.lotes_produzidos) > 0:
            ax.text(x, y - 0.5, f"📦 {len(vertice.lotes_produzidos)}", 
                   ha='center', fontsize=7, color='darkgreen')
    
    ax.set_xlim(-0.5, 8.5)
    ax.set_ylim(-0.5, 8.5)
    ax.set_aspect('equal')
    ax.axis('off')
    
    return fig

#---------------------------------------------------
# FUNÇÕES DE AUTENTICAÇÃO
#---------------------------------------------------

def verificar_login(username, password):
    """Verifica credenciais do administrador."""
    password_hash = hashlib.sha256(password.encode()).hexdigest()
    return username == ADMIN_USER and password_hash == ADMIN_PASSWORD_HASH

#---------------------------------------------------
# INTERFACE STREAMLIT - PÁGINAS
#---------------------------------------------------

def pagina_login():
    """Página de login."""
    st.title("🔐 Login de Administrador")
    
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        st.markdown("### Acesso ao Sistema")
        username = st.text_input("Usuário", key="login_user")
        password = st.text_input("Senha", type="password", key="login_pass")
        
        col_btn1, col_btn2 = st.columns(2)
        with col_btn1:
            if st.button("🔓 Entrar como Admin", use_container_width=True):
                if verificar_login(username, password):
                    st.session_state.logged_in = True
                    st.session_state.is_admin = True
                    st.success("Login realizado com sucesso!")
                    st.rerun()
                else:
                    st.error("Credenciais inválidas!")
        
        with col_btn2:
            if st.button("👤 Entrar como Usuário", use_container_width=True):
                st.session_state.logged_in = True
                st.session_state.is_admin = False
                st.rerun()
        
        # st.info("💡 **Credenciais padrão:** admin / admin123")

def pagina_gerenciar_grafo():
    """Página de gerenciamento do grafo (apenas admin)."""
    st.title("⚙️ Gerenciar Grafo")
    
    tabs = st.tabs(["➕ Adicionar Nó", "✏️ Editar Nó", "🗑️ Remover Nó", "🔗 Gerenciar Conexões"])
    
    # Tab 1: Adicionar Nó
    with tabs[0]:
        st.subheader("Adicionar Novo Nó")
        col1, col2 = st.columns(2)
        
        with col1:
            novo_id = st.text_input("ID do Nó", key="novo_id")
            novo_nome = st.text_input("Nome", key="novo_nome")
            novo_tipo = st.selectbox("Tipo", ["FAZENDA", "FABRICA", "CD", "SUPERMERCADO"], key="novo_tipo")
        
        with col2:
            novo_x = st.number_input("Posição X", min_value=0.0, max_value=8.0, value=4.0, step=0.5, key="novo_x")
            novo_y = st.number_input("Posição Y", min_value=0.0, max_value=8.0, value=4.0, step=0.5, key="novo_y")
        
        if st.button("➕ Adicionar Nó", type="primary"):
            if novo_id and novo_nome:
                if novo_id not in st.session_state.grafo.vertices:
                    vertice = Vertice(novo_id, novo_tipo, novo_nome, (novo_x, novo_y))
                    st.session_state.grafo.adicionar_vertice(vertice)
                    st.success(f"Nó '{novo_nome}' adicionado com sucesso!")
                    st.rerun()
                else:
                    st.error("ID já existe! Escolha outro ID.")
            else:
                st.error("Preencha todos os campos!")
    
    # Tab 2: Editar Nó
    with tabs[1]:
        st.subheader("Editar Nó Existente")
        
        if st.session_state.grafo.vertices:
            no_para_editar = st.selectbox(
                "Selecione o nó para editar",
                options=list(st.session_state.grafo.vertices.keys()),
                format_func=lambda x: f"{st.session_state.grafo.get_vertice(x).nome} ({x})",
                key="editar_no_select"
            )
            
            if no_para_editar:
                vertice = st.session_state.grafo.get_vertice(no_para_editar)
                
                col1, col2 = st.columns(2)
                with col1:
                    edit_nome = st.text_input("Nome", value=vertice.nome, key="edit_nome")
                    edit_tipo = st.selectbox("Tipo", ["FAZENDA", "FABRICA", "CD", "SUPERMERCADO"], 
                                           index=["FAZENDA", "FABRICA", "CD", "SUPERMERCADO"].index(vertice.tipo),
                                           key="edit_tipo")
                
                with col2:
                    edit_x = st.number_input("Posição X", min_value=0.0, max_value=8.0, 
                                           value=float(vertice.pos[0]), step=0.5, key="edit_x")
                    edit_y = st.number_input("Posição Y", min_value=0.0, max_value=8.0, 
                                           value=float(vertice.pos[1]), step=0.5, key="edit_y")
                
                if st.button("💾 Salvar Alterações", type="primary"):
                    vertice.nome = edit_nome
                    vertice.tipo = edit_tipo
                    vertice.pos = (edit_x, edit_y)
                    st.success("Nó atualizado com sucesso!")
                    st.rerun()
        else:
            st.info("Nenhum nó disponível para editar.")
    
    # Tab 3: Remover Nó
    with tabs[2]:
        st.subheader("Remover Nó")
        
        if st.session_state.grafo.vertices:
            no_para_remover = st.selectbox(
                "Selecione o nó para remover",
                options=list(st.session_state.grafo.vertices.keys()),
                format_func=lambda x: f"{st.session_state.grafo.get_vertice(x).nome} ({x})",
                key="remover_no_select"
            )
            
            st.warning("⚠️ Esta ação também removerá todas as conexões relacionadas a este nó!")
            
            if st.button("🗑️ Remover Nó", type="primary"):
                st.session_state.grafo.remover_vertice(no_para_remover)
                st.success("Nó removido com sucesso!")
                st.rerun()
        else:
            st.info("Nenhum nó disponível para remover.")
    
    # Tab 4: Gerenciar Conexões
    with tabs[3]:
        st.subheader("Gerenciar Conexões (Arestas)")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("#### ➕ Adicionar Conexão")
            if len(st.session_state.grafo.vertices) >= 2:
                vertices_ids = list(st.session_state.grafo.vertices.keys())
                
                origem_con = st.selectbox(
                    "Nó de Origem",
                    options=vertices_ids,
                    format_func=lambda x: f"{st.session_state.grafo.get_vertice(x).nome} ({x})",
                    key="add_con_origem"
                )
                
                destino_con = st.selectbox(
                    "Nó de Destino",
                    options=vertices_ids,
                    format_func=lambda x: f"{st.session_state.grafo.get_vertice(x).nome} ({x})",
                    key="add_con_destino"
                )
                
                if st.button("🔗 Adicionar Conexão"):
                    if origem_con != destino_con:
                        st.session_state.grafo.adicionar_aresta(origem_con, destino_con)
                        st.success("Conexão adicionada!")
                        st.rerun()
                    else:
                        st.error("Origem e destino devem ser diferentes!")
            else:
                st.info("Adicione pelo menos 2 nós para criar conexões.")
        
        with col2:
            st.markdown("#### 🗑️ Remover Conexão")
            if st.session_state.grafo.arestas:
                aresta_para_remover = st.selectbox(
                    "Selecione a conexão",
                    options=range(len(st.session_state.grafo.arestas)),
                    format_func=lambda i: f"{st.session_state.grafo.get_vertice(st.session_state.grafo.arestas[i].origem_id).nome} → {st.session_state.grafo.get_vertice(st.session_state.grafo.arestas[i].destino_id).nome}",
                    key="remover_con_select"
                )
                
                if st.button("🗑️ Remover Conexão"):
                    aresta = st.session_state.grafo.arestas[aresta_para_remover]
                    st.session_state.grafo.remover_aresta(aresta.origem_id, aresta.destino_id)
                    st.success("Conexão removida!")
                    st.rerun()
            else:
                st.info("Nenhuma conexão disponível.")

def pagina_gerenciar_lotes():
    """Página de gerenciamento de lotes (apenas admin)."""
    st.title("📦 Gerenciar Lotes")
    
    tabs = st.tabs(["➕ Adicionar Lote", "🔗 Associar Lote a Aresta", "📋 Ver Lotes"])
    
    # Tab 1: Adicionar Lote a um Nó
    with tabs[0]:
        st.subheader("Adicionar Lote a um Nó")
        
        if st.session_state.grafo.vertices:
            col1, col2 = st.columns(2)
            
            with col1:
                no_lote = st.selectbox(
                    "Selecione o Nó",
                    options=list(st.session_state.grafo.vertices.keys()),
                    format_func=lambda x: f"{st.session_state.grafo.get_vertice(x).nome} ({x})",
                    key="no_lote_select"
                )
                
                codigo_lote = st.text_input("Código do Lote", key="codigo_lote")
                produto_lote = st.text_input("Produto", key="produto_lote")
            
            with col2:
                data_lote = st.date_input("Data de Produção", key="data_lote")
            
            if st.button("➕ Adicionar Lote ao Nó", type="primary"):
                if codigo_lote and produto_lote:
                    vertice = st.session_state.grafo.get_vertice(no_lote)
                    lote = Lote(codigo_lote, produto_lote, str(data_lote))
                    vertice.lotes_produzidos.append(lote)
                    st.success(f"Lote '{codigo_lote}' adicionado ao nó '{vertice.nome}'!")
                    st.rerun()
                else:
                    st.error("Preencha todos os campos!")
        else:
            st.info("Adicione nós primeiro.")
    
    # Tab 2: Associar Lote a Aresta
    with tabs[1]:
        st.subheader("Associar Lote a uma Conexão (Aresta)")
        
        if st.session_state.grafo.arestas:
            aresta_idx = st.selectbox(
                "Selecione a Conexão",
                options=range(len(st.session_state.grafo.arestas)),
                format_func=lambda i: f"{st.session_state.grafo.get_vertice(st.session_state.grafo.arestas[i].origem_id).nome} → {st.session_state.grafo.get_vertice(st.session_state.grafo.arestas[i].destino_id).nome}",
                key="aresta_lote_select"
            )
            
            codigo_lote_aresta = st.text_input("Código do Lote", key="codigo_lote_aresta")
            
            if st.button("🔗 Associar Lote", type="primary"):
                if codigo_lote_aresta:
                    aresta = st.session_state.grafo.arestas[aresta_idx]
                    if codigo_lote_aresta not in aresta.lotes:
                        aresta.lotes.append(codigo_lote_aresta)
                        st.success(f"Lote '{codigo_lote_aresta}' associado à conexão!")
                        st.rerun()
                    else:
                        st.warning("Este lote já está associado a esta conexão.")
                else:
                    st.error("Digite o código do lote!")
        else:
            st.info("Adicione conexões primeiro.")
    
    # Tab 3: Ver Todos os Lotes
    with tabs[2]:
        st.subheader("Lotes no Sistema")
        
        for id, vertice in st.session_state.grafo.vertices.items():
            if vertice.lotes_produzidos:
                with st.expander(f"📦 {vertice.nome} ({len(vertice.lotes_produzidos)} lotes)"):
                    for lote in vertice.lotes_produzidos:
                        st.write(f"**Código:** {lote.codigo}")
                        st.write(f"**Produto:** {lote.produto}")
                        st.write(f"**Data:** {lote.data_producao}")
                        st.divider()

def pagina_rastreamento():
    """Página principal de rastreamento."""
    st.title("🔍 Rastreador de Contaminação na Supply Chain")
    
    # Layout em colunas
    col1, col2 = st.columns([2, 1])
    
    with col2:
        st.subheader("⚙️ Controles")
        
        # Seleção de nó
        st.markdown("#### 1️⃣ Selecione um Nó")
        if st.session_state.grafo.vertices:
            opcoes_nos = {f"{v.nome} ({v.tipo})": v.id 
                         for v in st.session_state.grafo.vertices.values()}
            
            no_selecionado_nome = st.selectbox(
                "Escolha um nó:",
                options=list(opcoes_nos.keys()),
                index=0,
                key="no_selecionado"
            )
            
            st.session_state.no_selecionado_id = opcoes_nos[no_selecionado_nome]
            no_atual = st.session_state.grafo.get_vertice(st.session_state.no_selecionado_id)
            st.info(f"**Selecionado:** {no_atual.nome} ({no_atual.tipo})")
        else:
            st.warning("⚠️ Nenhum nó disponível. Admin deve adicionar nós primeiro.")
            return
        
        st.markdown("---")
        
        # Filtro de lote
        st.markdown("#### 2️⃣ Filtrar por Lote (Opcional)")
        
        # Coletar todos os códigos de lote disponíveis
        todos_lotes = set()
        for vertice in st.session_state.grafo.vertices.values():
            for lote in vertice.lotes_produzidos:
                todos_lotes.add(lote.codigo)
        
        if todos_lotes:
            usar_filtro = st.checkbox("Rastrear lote específico", key="usar_filtro_lote")
            
            if usar_filtro:
                codigo_lote_filtro = st.selectbox(
                    "Código do Lote:",
                    options=sorted(list(todos_lotes)),
                    key="lote_filtro"
                )
            else:
                codigo_lote_filtro = None
        else:
            codigo_lote_filtro = None
            st.info("💡 Nenhum lote cadastrado ainda.")
        
        st.markdown("---")
        
        # Botões de ação
        st.markdown("#### 3️⃣ Execute os Algoritmos")
        
        col_bfs, col_dfs = st.columns(2)
        
        with col_bfs:
            if st.button("🔴 BFS", use_container_width=True, help="Rastrear Propagação"):
                with st.spinner("Executando BFS..."):
                    st.session_state.grafo.resetar_status()
                    resultado = bfs_com_lote(
                        st.session_state.grafo, 
                        st.session_state.no_selecionado_id,
                        codigo_lote_filtro
                    )
                    st.session_state.resultado_bfs = resultado
                    st.session_state.resultado_dfs = None
                    st.session_state.lote_atual = codigo_lote_filtro
                st.success("BFS concluído!")
        
        with col_dfs:
            if st.button("🔵 DFS", use_container_width=True, help="Investigar Origem"):
                with st.spinner("Executando DFS..."):
                    st.session_state.grafo.resetar_status()
                    grafo_invertido = inverter_grafo(
                        st.session_state.grafo,
                        codigo_lote_filtro
                    )
                    resultado = dfs_com_lote(
                        grafo_invertido, 
                        st.session_state.no_selecionado_id
                    )
                    st.session_state.resultado_dfs = resultado
                    st.session_state.resultado_bfs = None
                    st.session_state.lote_atual = codigo_lote_filtro
                st.success("DFS concluído!")
        
        if st.button("🔄 Resetar", use_container_width=True):
            st.session_state.grafo.resetar_status()
            st.session_state.resultado_bfs = None
            st.session_state.resultado_dfs = None
            st.session_state.lote_atual = None
            st.rerun()
        
        st.markdown("---")
        
        # Resultados
        if st.session_state.get('resultado_bfs'):
            st.markdown("#### 📋 Resultado BFS")
            if st.session_state.get('lote_atual'):
                st.write(f"🏷️ **Lote:** {st.session_state.lote_atual}")
            st.markdown("**Nós alcançados:**")
            nos_afetados = [st.session_state.grafo.get_vertice(id).nome 
                           for id in st.session_state.resultado_bfs]
            for i, nome in enumerate(nos_afetados, 1):
                st.write(f"{i}. {nome}")
            st.metric("Total de nós afetados", len(nos_afetados))
        
        if st.session_state.get('resultado_dfs'):
            st.markdown("#### 📋 Resultado DFS")
            if st.session_state.get('lote_atual'):
                st.write(f"🏷️ **Lote:** {st.session_state.lote_atual}")
            st.markdown("**Caminho até a origem:**")
            caminho = [st.session_state.grafo.get_vertice(id).nome 
                      for id in st.session_state.resultado_dfs]
            for i, nome in enumerate(caminho, 1):
                st.write(f"{i}. {nome}")
            
            # Identificar a origem (primeiro elemento do caminho)
            if len(caminho) > 0:
                origem_vertice = st.session_state.grafo.get_vertice(st.session_state.resultado_dfs[0])
                st.success(f"🎯 **Origem:** {origem_vertice.nome} ({origem_vertice.tipo})")
    
    with col1:
        st.subheader("📊 Visualização do Grafo")
        
        # Desenhar grafo
        if st.session_state.get('resultado_bfs'):
            fig = desenhar_grafo(
                st.session_state.grafo, 
                st.session_state.resultado_bfs,
                "CONTAMINADO",
                st.session_state.get('lote_atual')
            )
        elif st.session_state.get('resultado_dfs'):
            fig = desenhar_grafo(
                st.session_state.grafo, 
                st.session_state.resultado_dfs,
                "CAMINHO_ORIGEM",
                st.session_state.get('lote_atual')
            )
        else:
            fig = desenhar_grafo(st.session_state.grafo)
        
        st.pyplot(fig)
        plt.close()
    
    # Informações adicionais
    with st.expander("ℹ️ Sobre os Algoritmos"):
        st.markdown("""
        ### 🔴 BFS (Busca em Largura)
        - **Objetivo:** Rastrear a propagação da contaminação
        - **Como funciona:** Explora todos os vizinhos de um nó antes de avançar para o próximo nível
        - **Uso:** Identificar todos os produtos/locais potencialmente afetados por uma contaminação
        - **Com Lote:** Considera apenas caminhos onde o lote específico passou
        
        ### 🔵 DFS (Busca em Profundidade)
        - **Objetivo:** Investigar a origem da contaminação
        - **Como funciona:** Segue um caminho até encontrar a fonte (nó sem predecessores)
        - **Uso:** Rastrear de volta até o ponto inicial da contaminação na cadeia de suprimentos
        - **Com Lote:** Rastreia apenas o caminho específico do lote selecionado
        
        ### 📦 Sistema de Lotes
        - Cada nó pode produzir/processar múltiplos lotes
        - Cada conexão (aresta) registra quais lotes passaram por ela
        - Permite rastreamento preciso: de qual fazenda veio determinado lote
        """)

#---------------------------------------------------
# FUNÇÕES AUXILIARES
#---------------------------------------------------

def criar_grafo_exemplo():
    """Cria um grafo de exemplo com lotes."""
    grafo = Grafo()
    
    # Vértices
    grafo.adicionar_vertice(Vertice("F1", "FAZENDA", "Faz. Sol", (1, 3)))
    grafo.adicionar_vertice(Vertice("F2", "FAZENDA", "Faz. Lua", (1, 6)))
    grafo.adicionar_vertice(Vertice("FB1", "FABRICA", "Fáb. Paçoca", (3, 2)))
    grafo.adicionar_vertice(Vertice("FB2", "FABRICA", "Fáb. Óleo", (3, 4)))
    grafo.adicionar_vertice(Vertice("FB3", "FABRICA", "Fáb. Doce", (3, 6)))
    grafo.adicionar_vertice(Vertice("CD1", "CD", "CD Sudeste", (5, 3)))
    grafo.adicionar_vertice(Vertice("CD2", "CD", "CD Nordeste", (5, 6)))
    grafo.adicionar_vertice(Vertice("S1", "SUPERMERCADO", "Super. A", (7, 1)))
    grafo.adicionar_vertice(Vertice("S2", "SUPERMERCADO", "Super. B", (7, 2.5)))
    grafo.adicionar_vertice(Vertice("S3", "SUPERMERCADO", "Super. C", (7, 4)))
    grafo.adicionar_vertice(Vertice("S4", "SUPERMERCADO", "Super. D", (7, 5.5)))
    grafo.adicionar_vertice(Vertice("S5", "SUPERMERCADO", "Super. E", (7, 7)))

    # Arestas
    grafo.adicionar_aresta("F1", "FB1", ["L001", "L002"])
    grafo.adicionar_aresta("F1", "FB2", ["L001"])
    grafo.adicionar_aresta("F2", "FB2", ["L003"])
    grafo.adicionar_aresta("F2", "FB3", ["L004", "L005"])
    grafo.adicionar_aresta("FB1", "CD1", ["L001", "L002"])
    grafo.adicionar_aresta("FB2", "CD1", ["L001", "L003"])
    grafo.adicionar_aresta("FB2", "CD2", ["L003"])
    grafo.adicionar_aresta("FB3", "CD2", ["L004", "L005"])
    grafo.adicionar_aresta("CD1", "S1", ["L001"])
    grafo.adicionar_aresta("CD1", "S2", ["L002"])
    grafo.adicionar_aresta("CD1", "S3", ["L003"])
    grafo.adicionar_aresta("CD2", "S3", ["L004"])
    grafo.adicionar_aresta("CD2", "S4", ["L004"])
    grafo.adicionar_aresta("CD2", "S5", ["L005"])
    
    # Adicionar lotes aos nós
    grafo.get_vertice("F1").lotes_produzidos = [
        Lote("L001", "Amendoim", "2024-01-15"),
        Lote("L002", "Amendoim", "2024-01-20")
    ]
    grafo.get_vertice("F2").lotes_produzidos = [
        Lote("L003", "Amendoim", "2024-01-18"),
        Lote("L004", "Açúcar", "2024-01-22"),
        Lote("L005", "Açúcar", "2024-01-25")
    ]
    
    return grafo

#---------------------------------------------------
# APLICAÇÃO PRINCIPAL
#---------------------------------------------------

def main():
    st.set_page_config(
        page_title="Rastreador Supply Chain",
        page_icon="🔍",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    # Inicializar estado da sessão
    if 'logged_in' not in st.session_state:
        st.session_state.logged_in = False
    
    if 'is_admin' not in st.session_state:
        st.session_state.is_admin = False
    
    if 'grafo' not in st.session_state:
        st.session_state.grafo = criar_grafo_exemplo()
    
    if 'resultado_bfs' not in st.session_state:
        st.session_state.resultado_bfs = None
    
    if 'resultado_dfs' not in st.session_state:
        st.session_state.resultado_dfs = None
    
    if 'lote_atual' not in st.session_state:
        st.session_state.lote_atual = None
    
    # Verificar login
    if not st.session_state.logged_in:
        pagina_login()
        return
    
    # Sidebar
    with st.sidebar:
        st.title("🔍 Supply Chain Tracker")
        
        if st.session_state.is_admin:
            st.success("👨‍💼 Modo: Administrador")
        else:
            st.info("👤 Modo: Usuário")
        
        st.markdown("---")
        
        # Menu de navegação
        if st.session_state.is_admin:
            pagina = st.radio(
                "Navegação",
                ["🔍 Rastreamento", "⚙️ Gerenciar Grafo", "📦 Gerenciar Lotes"],
                key="menu_navegacao"
            )
        else:
            pagina = "🔍 Rastreamento"
            st.info("Apenas admin pode editar o grafo")
        
        st.markdown("---")
        
        # Estatísticas
        st.markdown("### 📊 Estatísticas")
        st.metric("Total de Nós", len(st.session_state.grafo.vertices))
        st.metric("Total de Conexões", len(st.session_state.grafo.arestas))
        
        total_lotes = sum(len(v.lotes_produzidos) 
                         for v in st.session_state.grafo.vertices.values())
        st.metric("Total de Lotes", total_lotes)
        
        st.markdown("---")
        
        if st.button("🚪 Sair", use_container_width=True):
            st.session_state.logged_in = False
            st.session_state.is_admin = False
            st.rerun()
    
    # Renderizar página selecionada
    if pagina == "🔍 Rastreamento":
        pagina_rastreamento()
    elif pagina == "⚙️ Gerenciar Grafo":
        pagina_gerenciar_grafo()
    elif pagina == "📦 Gerenciar Lotes":
        pagina_gerenciar_lotes()

if __name__ == "__main__":
    main()
