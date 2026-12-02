from pathlib import Path

BASE = Path(__file__).resolve().parent

GUI_CONFIG = BASE / "gui" / "gui_config"

SYNTAX_RULES = GUI_CONFIG / "syntax_rules.json"
COMPLETION_RULES = GUI_CONFIG / "completion_rules.json"