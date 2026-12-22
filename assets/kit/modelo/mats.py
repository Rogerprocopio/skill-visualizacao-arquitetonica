"""Materiais: catalogo do kit (materiais.json) + ajustes deste projeto (projeto/materiais.json, mesma forma; so o que muda)."""
import json, os
_A = os.path.dirname(os.path.abspath(__file__)); _P = os.path.join(os.environ.get("CASA_PROJETO", os.path.join(_A, "..", "projeto")), "materiais.json")
BASE = json.load(open(os.path.join(_A, "materiais.json"), encoding="utf-8")); PROPRIOS = json.load(open(_P, encoding="utf-8")) if os.path.exists(_P) else {}
MAT = {**BASE, **{k: {**BASE.get(k, {}), **v} for k, v in PROPRIOS.items() if not k.startswith("_")}}
