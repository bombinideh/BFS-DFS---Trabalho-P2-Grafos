# 🔍 Rastreador de Contaminação na Supply Chain

Sistema completo de rastreamento de produtos e lotes em cadeias de suprimentos usando algoritmos de grafos (BFS e DFS) com interface web moderna.

## ✨ Características Principais

### 🔐 Sistema de Autenticação
- **Login de Administrador**: Acesso completo ao sistema
- **Login de Usuário**: Acesso apenas ao rastreamento
- Credenciais padrão: `admin` / `admin123`

### ⚙️ Gerenciamento Completo do Grafo (Admin)
- **Adicionar/Editar/Remover Nós**: Gerenciar fazendas, fábricas, CDs e supermercados
- **Gerenciar Conexões**: Criar e remover arestas entre nós
- **Interface Intuitiva**: CRUD completo com validações

### 📦 Sistema de Lotes
- **Cadastro de Lotes**: Registrar produtos com código, nome e data de produção
- **Rastreamento por Lote**: Identificar exatamente qual fazenda produziu determinado lote
- **Associação a Conexões**: Marcar quais lotes passaram por cada aresta
- **Visualização**: Ver todos os lotes no sistema organizados por nó

### 🔍 Algoritmos de Rastreamento
- **BFS (Busca em Largura)**: Rastreia propagação de contaminação
- **DFS (Busca em Profundidade)**: Investiga origem da contaminação
- **Filtro por Lote**: Rastreamento preciso considerando apenas lotes específicos
- **Visualização Interativa**: Grafos coloridos mostrando resultados

## 🚀 Como Executar

### 1. Instalar as dependências

```bash
pip install -r requirements.txt
```

### 2. Executar a aplicação

```bash
streamlit run app_streamlit.py
```

A aplicação abrirá automaticamente no navegador em `http://localhost:8501`

## 📖 Como Usar

### Para Usuários

1. **Login**: Clique em "Entrar como Usuário"
2. **Selecionar Nó**: Escolha um nó da cadeia de suprimentos
3. **Filtrar por Lote** (Opcional): Marque a opção e selecione um código de lote
4. **Executar Algoritmo**:
   - **BFS**: Ver quais nós seriam afetados pela contaminação
   - **DFS**: Rastrear a origem da contaminação até a fazenda
5. **Analisar Resultados**: Visualizar grafo colorido e lista de nós afetados

### Para Administradores

#### Gerenciar Grafo
1. **Adicionar Nó**: 
   - Defina ID, nome, tipo e posição
   - Tipos disponíveis: FAZENDA, FABRICA, CD, SUPERMERCADO

2. **Editar Nó**:
   - Selecione o nó e modifique suas propriedades
   
3. **Remover Nó**:
   - Remove o nó e todas suas conexões

4. **Gerenciar Conexões**:
   - Adicionar: Escolha origem e destino
   - Remover: Selecione a conexão a remover

#### Gerenciar Lotes
1. **Adicionar Lote a Nó**:
   - Selecione o nó
   - Informe código, produto e data de produção

2. **Associar Lote a Conexão**:
   - Selecione a aresta
   - Informe o código do lote que passou por ela
   - Permite rastreamento preciso do caminho do lote

3. **Ver Lotes**:
   - Visualizar todos os lotes cadastrados por nó

## 🎨 Legenda de Cores

### Tipos de Nós
- 🟢 **Verde**: Fazenda (origem da matéria-prima)
- 🟡 **Amarelo**: Fábrica (processamento)
- 🔵 **Azul**: Centro de Distribuição
- 🔴 **Vermelho**: Supermercado (ponto de venda)

### Status de Rastreamento
- 🟣 **Roxo**: Nó selecionado
- 🟠 **Rosa**: Nós contaminados (resultado BFS)
- 🟠 **Laranja**: Caminho até origem (resultado DFS)
- 🔴 **Vermelho (Aresta)**: Aresta por onde o lote específico passou

## 💡 Casos de Uso

### Exemplo 1: Rastreamento de Contaminação
**Cenário**: Um lote de amendoim foi contaminado na Fazenda Sol.

**Passos**:
1. Login como usuário
2. Selecionar nó "Faz. Sol"
3. Marcar filtro de lote e selecionar "L001"
4. Clicar em BFS
5. **Resultado**: Sistema mostra todos os produtos e locais afetados pelo lote L001

### Exemplo 2: Investigação de Origem
**Cenário**: Produto contaminado encontrado no Super. A.

**Passos**:
1. Login como usuário
2. Selecionar nó "Super. A"
3. Marcar filtro de lote e selecionar o código do lote suspeito
4. Clicar em DFS
5. **Resultado**: Sistema traça o caminho de volta até a fazenda de origem

### Exemplo 3: Gestão da Cadeia (Admin)
**Cenário**: Nova fazenda entra na cadeia de suprimentos.

**Passos**:
1. Login como admin (`admin` / `admin123`)
2. Ir em "Gerenciar Grafo"
3. Adicionar novo nó tipo FAZENDA
4. Criar conexões com as fábricas
5. Ir em "Gerenciar Lotes"
6. Cadastrar lotes produzidos pela nova fazenda
7. Associar lotes às conexões criadas

## 🛠️ Tecnologias

- **Python 3.7+**
- **Streamlit**: Framework web para interface
- **Matplotlib**: Visualização de grafos
- **Estruturas de Dados**: Grafos direcionados ponderados
- **Algoritmos**: BFS e DFS adaptados para rastreamento

## 📁 Estrutura do Projeto

```
.
├── app_streamlit.py          # Aplicação completa
├── requirements.txt          # Dependências Python
└── README.md                 # Este arquivo
```

## 🔒 Segurança

- Senhas são hasheadas com SHA-256
- Em produção, recomenda-se usar sistema de autenticação mais robusto
- Considere implementar banco de dados para persistência



## 📝 Licença

Este projeto é para fins educacionais.

## 👥 Contribuições

Desenvolvido para demonstrar aplicação prática de algoritmos de busca em largura e profundidade em problemas do mundo real.

