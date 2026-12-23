# FlowMeter

[![CI](https://github.com/chrisoel/FlowMeter/actions/workflows/ci.yml/badge.svg)](https://github.com/chrisoel/FlowMeter/actions/workflows/ci.yml)
[![Coverage](https://img.shields.io/badge/Coverage-100%25-brightgreen)](pyproject.toml)
[![Linter](https://img.shields.io/badge/Linter-ruff-blue)](pyproject.toml)
[![Typprüfung](https://img.shields.io/badge/mypy-strict-blue)](pyproject.toml)

> **Studienprojekt:** Dieses Projekt ist im Rahmen meines Studiums entstanden.

Ein Werkzeug zum Nachverfolgen vom Energieverbrauch eines Haushalts.

## Tests und Linter

Benötigt wird Python ab Version 3.12 mit tkinter. Die Werkzeuge stehen in [`requirements-dev.txt`](requirements-dev.txt), ihre Einstellungen in [`pyproject.toml`](pyproject.toml):

```sh
pip install -r requirements-dev.txt
ruff check .
ruff format --check .
mypy
pytest
```

Die Tests öffnen kurz echte Fenster und arbeiten nur mit temporären Datenbanken. Unter Linux ohne Bildschirm hilft `xvfb-run -a pytest`. Der Testlauf schlägt fehl, wenn die Abdeckung unter den Wert `fail_under` in `pyproject.toml` fällt.

## SBOM

Die Datei [`sbom.cdx.json`](sbom.cdx.json) enthält die Software Bill of Materials im Format [CycloneDX 1.7](https://cyclonedx.org/docs/1.7/json/) (Laufzeitabhängigkeiten inkl. transitiver Abhängigkeiten).
