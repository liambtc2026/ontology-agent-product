from html.parser import HTMLParser
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parent
HTML_PATH = ROOT / "index.html"
README_PATH = ROOT / "README.md"
START_PATH = ROOT / "start-preview.sh"


class ProductParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.h1 = 0
        self.buttons = 0
        self.textareas = 0
        self.selects = 0
        self.scenario_cards = 0
        self.chat_panels = 0
        self.workbenches = 0
        self.current_classes = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = set((attrs.get("class") or "").split())
        if tag == "h1":
            self.h1 += 1
        if tag == "button":
            self.buttons += 1
        if tag == "textarea":
            self.textareas += 1
        if tag == "select":
            self.selects += 1
        if "scenario-card" in classes:
            self.scenario_cards += 1
        if "chat-panel" in classes:
            self.chat_panels += 1
        if "workbench" in classes:
            self.workbenches += 1


def check(name, passed, detail):
    return {"name": name, "passed": bool(passed), "detail": detail}


def main():
    html = HTML_PATH.read_text(encoding="utf-8")
    readme = README_PATH.read_text(encoding="utf-8")
    start = START_PATH.read_text(encoding="utf-8")

    parser = ProductParser()
    parser.feed(html)

    required_terms = {
        "首页单一场景入口": ["ONTOLOGY SCENARIO CENTER", "智能场景中心", "scenarioGrid", "售前智能助手"],
        "子场景三栏操作界面": ["workflow-panel", "chat-panel", "ontology-panel", "场景工作流", "调用模型运行情况", "对话调用本体内容"],
        "三角色模型": ["知识库", "本体", "Agent", "三角色协同"],
        "本体对象链": ["Customer", "Material", "Pain", "Requirement", "Solution", "Evidence", "Action"],
        "对话生成文档": ["sendChat", "buildMarkdown", "inferDocType", "downloadMarkdown"],
        "文档类型": ["客户研究报告", "售前准备报告", "需求矩阵", "PPT 页面大纲", "客户补资料清单", "本体对象定义", "痛点问题卡", "方案模块清单", "Agent 工作流", "质量检查报告", "价值复盘报告"],
        "端口隔离": ["5191"],
    }

    results = [
        check("index.html exists", HTML_PATH.exists(), str(HTML_PATH)),
        check("README exists", README_PATH.exists(), str(README_PATH)),
        check("start script exists", START_PATH.exists(), str(START_PATH)),
        check("has one homepage H1", parser.h1 == 1, f"h1={parser.h1}"),
        check("has interactive controls", parser.buttons >= 5 and parser.textareas >= 1, f"buttons={parser.buttons}, textareas={parser.textareas}, selects={parser.selects}"),
        check("has workbench and chat panel", parser.workbenches >= 1 and parser.chat_panels >= 1, f"workbenches={parser.workbenches}, chat_panels={parser.chat_panels}"),
        check("does not use 5173", "5173" not in html and "5173" not in start, "5173 absent from product runtime files"),
        check("uses fixed 5191 preview port", "5191" in readme and "5191" in start, "README and start script include 5191"),
        check("homepage screenshot content removed", all(term not in html for term in ["side-foot", "当前 MVP", "<nav class=\"nav\"", "data-page=\"home\""]), "sidebar nav and MVP box removed"),
    ]

    for name, terms in required_terms.items():
        haystack = readme if name == "端口隔离" else html
        missing = [term for term in terms if term not in haystack]
        results.append(check(name, not missing, "missing=" + ", ".join(missing) if missing else "ok"))

    scenario_ids = sorted(set(re.findall(r"id: '([^']+)'", html)))
    doc_templates = sorted(set(re.findall(r"if \(type === '([^']+)'\)", html)) | {"prep"})
    results.extend(
        [
            check(
                "has one homepage scenario entry",
                "scenario.id === 'presales'" in html and "const homeScenarios = scenarios.filter" in html,
                "home render filters to presales scenario only",
            ),
            check(
                "keeps left-side capability entries configured",
                len(scenario_ids) >= 5,
                "scenarios=" + ", ".join(scenario_ids),
            ),
            check(
                "has eleven document generation templates",
                {"research", "prep", "matrix", "ppt", "request", "ontology", "pain", "solution", "workflow", "quality", "value"}.issubset(set(doc_templates)),
                "templates=" + ", ".join(doc_templates),
            ),
            check(
                "three-role model is explicit",
                all(term in html for term in ["知识库", "本体", "Agent", "三角色协同", "业务对象链"]),
                "knowledgebase/ontology/agent + object chain",
            ),
            check(
                "home follows single-entry scenario-center pattern",
                all(term in html for term in ["scenario-center", "scenario-card", "售前智能助手", "进入场景", "适用：", "产物："]),
                "single scenario card with users and artifacts",
            ),
            check(
                "fuses presales capabilities into one workbench",
                all(term in html for term in ["capability-list", "客户研究", "方案资料", "本体建模", "Agent流程", "质量复盘"]),
                "capability map covers research, documents, ontology, workflow and review",
            ),
            check(
                "subscene has operational controls",
                all(term in html for term in ["对话生成文档", "chatText", "生成文档", "复制 Markdown", "下载 MD"]),
                "chat prompt, preview, copy and download controls",
            ),
            check(
                "subscene follows three-column requirement",
                all(term in html for term in ["workflow-panel", "model-status", "chat-panel", "ontology-panel", "ontology-call-list"]),
                "left workflow/model, middle chat, right ontology calls",
            ),
            check(
                "has in-page self check",
                all(term in html for term in ["runSelfCheck", "运行页面自检", "页面自检", "status:"]),
                "browser-side self check button and output",
            ),
        ]
    )
    failed = [item for item in results if not item["passed"]]
    print("# Product Verification")
    for item in results:
        mark = "PASS" if item["passed"] else "FAIL"
        print(f"- {mark}: {item['name']} ({item['detail']})")
    print(f"status: {'PASS' if not failed else 'FAIL'}")
    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    main()
