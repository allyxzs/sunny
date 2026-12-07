<div align="center">
  <img src="assets/sunny-logo.svg" width="100" alt="Sunny folder with a rising sun logo">
  <h1>Sunny</h1>
  <p><strong>Seus arquivos. Um lugar mais leve.</strong><br>Um explorador desktop local, acolhedor e organizado para Windows, macOS e Linux.</p>
  <p>
    <img src="https://img.shields.io/badge/Python-3.10%2B-39705a?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.10+">
    <img src="https://img.shields.io/badge/desktop-Tkinter-f3b63f?style=for-the-badge" alt="Tkinter">
    <img src="https://img.shields.io/badge/license-MIT-638d70?style=for-the-badge" alt="MIT License">
  </p>
</div>

<p align="center"><img src="assets/sunny-preview.png" alt="Prévia ilustrada da interface do explorador de arquivos Sunny" width="100%"></p>

## Um pouco de sol na sua organização

O **Sunny** é um explorador de arquivos desktop que ajuda você a navegar por pastas locais com clareza e tranquilidade. Abra um diretório, encontre itens pela busca, visualize detalhes e faça as tarefas do dia a dia em uma interface simples.

<p align="center"><img src="assets/sunny-demo.gif" alt="Demonstração da seleção e pré-visualização de arquivos no Sunny" width="92%"></p>

## Feito para o dia a dia

| Ferramenta | O que faz |
| --- | --- |
| Navegação familiar | Acessa Início, Área de trabalho, Downloads, Documentos, Imagens e unidades locais. |
| Busca instantânea | Filtra nomes de arquivos e pastas na pasta atual. |
| Pré-visualização | Mostra metadados e trechos de arquivos de texto; imagens podem ser visualizadas com Pillow. |
| Organização | Cria arquivos e pastas, renomeia, copia, recorta e cola. |
| Lixeira do sistema | Envia itens à lixeira, com confirmação, usando Send2Trash. |
| Arquivos ocultos | Alterna a exibição de itens iniciados por ponto. |
| Privacidade local | Trabalha diretamente com o sistema de arquivos do computador, sem telemetria ou conta. |

## Comece a usar

Requer **Python 3.10 ou superior** e Tkinter. Instale as dependências opcionais de prévia e lixeira e inicie o app:

```bash
python -m pip install -r requirements.txt
python main.py
```

No Linux, se o Tkinter não vier com sua distribuição Python, instale o pacote `python3-tk` do sistema. Também é possível abrir uma pasta específica ao iniciar:

```bash
python main.py ~/Downloads
```

Os atalhos abaixo agilizam a navegação:

| Atalho | Ação |
| --- | --- |
| `Ctrl + L` | Editar o caminho da pasta |
| `Ctrl + F` | Buscar nesta pasta |
| `Alt + ←` / `Alt + →` | Voltar / avançar |
| `Backspace` | Subir uma pasta |
| `Ctrl + N` | Criar pasta |
| `F2` | Renomear item selecionado |
| `Delete` | Mover item selecionado para a lixeira |
| `Ctrl + C` / `Ctrl + X` / `Ctrl + V` | Copiar / recortar / colar |

## Tecnologia

O Sunny usa **Python + Tkinter** porque essa combinação oferece uma janela desktop nativa com acesso direto aos arquivos, sem um runtime web incorporado ou serviços em nuvem. A interface usa widgets padrão do Python e dependências pequenas para mostrar imagens e integrar a lixeira do sistema.

```text
Sunny/
├── main.py                 # Aplicação, navegação e operações locais
├── requirements.txt        # Pillow e Send2Trash
├── assets/
│   ├── sunny-logo.svg
│   ├── sunny-preview.png
│   └── sunny-demo.gif
├── run.sh
└── run.bat
```

## Um projeto de allyxzs

Criado por [@allyxzs](https://github.com/allyxzs), com carinho por uma área de trabalho mais leve.

<div align="center"><sub>☀ Organize com calma. Encontre tudo com Sunny.</sub></div>
