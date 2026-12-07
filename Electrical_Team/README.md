# Electrical Team

<!--This folder is made to organise wiring diagrams -->


## Folder Structure

```
Electrical_Team/
├── README.md
├── Junction Box
	├── DCDC_Convertor
	├── IMD
	├── BMS
└── ...
```

## Setup in terminal

WireViz is used to render the wiring diagrams.

### Windows

1. Install **Python 3.13** and **Graphviz** (`winget install Graphviz.Graphviz`)
2. Create the venv and install WireViz:

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### Mac

1. Install **Python 3.13** and **Graphviz** with [Homebrew](https://brew.sh):

```bash
brew install python@3.13 graphviz
```

2. Create the venv and install WireViz:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

