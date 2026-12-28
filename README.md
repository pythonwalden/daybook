<div align="center">
<img src="assets/banner.png" width="100%" alt="写日记 Daybook 横幅：奶油色纸页与桃橙色夜灯，右侧是一张真实软件界面的截图，大字写着「写日记」">

# 写日记 · Daybook

**一款同时维护文本日记和 WPS 账本的 Windows 桌面应用。**

在 PySide6 界面填写当天记录，确认预览后，程序先备份账本，再通过 COM 调用独立的 WPS 表格实例写入消费明细。补写日记时按日期定位，只替换当天的段落。

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![PySide6](https://img.shields.io/badge/UI-PySide6-6B8E6E?style=flat-square&logo=qt&logoColor=white)](main.py)
[![Platform](https://img.shields.io/badge/Windows-%2B%20WPS-CB7653?style=flat-square)](src/diary_app/bill_writer.py)
[![Tests](https://img.shields.io/badge/tests-47%20passed%20%2B%204%20optional-7D9B76?style=flat-square)](tests/)
[![License](https://img.shields.io/badge/license-MIT-c16b46?style=flat-square)](LICENSE)

[五个问题](#五个问题) · [它能做什么](#写完之后会发生什么) · [马上开始](#今晚就能写) · [架构](#它是怎么工作的) · [边界](#诚实的边界) · [开发方式](#开发方式)

</div>

---

![写日记的确认页：上方是六行合成消费记录的表格，下方是日记预览，右下角是桃橙色的「写日记」按钮。](assets/screenshot.png)

<sub>真实运行的 Qt 界面（offscreen 渲染）：临时配置 + **合成回答**。截图里没有真实日记、真实账单或真实消费数据。这是点击「写日记」前的确认页。</sub>

## 为什么是五个问题

同一顿饭，日记里要记吃了什么，账本里要记花了多少钱。写日记时只录入一次，程序把金额和说明整理成账单行，把当天的回答排成一段文本。

> 今天吃了什么？洗澡了吗？还花了什么？今天学了什么、做了什么？明天打算做什么？

两份内容都可以先预览。整理过程按本地规则执行，无需联网或调用模型。

## 五个问题

| | 问题 | 你看到什么 |
|---|---|---|
| **01** | 今天吃了什么？ | 早餐 / 午餐 / 晚餐 / 夜宵四行：可以写吃了什么、花了多少；不吃的餐次勾「无」。 |
| **02** | 今天洗澡了吗？ | 「洗了」会自动记 **2 元**；「没洗」就不记。 |
| **03** | 还有其他消费吗？ | 5 组、21 个快捷项（交通 / 零食饮料 / 娱乐 / 订阅 / 网购日用），也可以加任意自定义条目和备注。 |
| **04** | 今天学了什么 / 做了什么？ | 一块可以随便写的文本区。写多少都行，空着也可以。 |
| **05** | 明天打算做什么？ | 再给明天留一句话。 |

无论前面的回答是什么，每天都会自动记一行 **喝水 1 元**。全部回答会先进入一张确认页：上面核对账单行，下面预览日记正文，再点「写日记」。还可以用日期选择器补记过去的日子。

## 写完之后会发生什么

```text
  五个问题  ──▶  确认页：账单 + 日记预览
                      │
                      ▼
               先备份 账单表_备份.xls
                      │
                      ▼
       WPS 表格「主页」的 B–E 列 ← 日期 / 项目 / 金额 / 备注
                      │
                      ▼
              日记.txt ：追加或替换当天这一页
```

- **账单**：通过 WPS 表格的 COM 自动化接口写入已有工作簿的「主页」工作表。账目按日期排好，新的一天接在最后；同一天再写会接在当天后面。日期是历史缺口时会先问你是否插入行。
- **日记**：写在账单文件同目录的 `日记.txt`（UTF-8）。同一天重复写会整体替换那一天的段落，不会不断堆出重复的「今天」。
- **结果页**分别报告账单和日记是否成功，以及文件路径。一处失败不会把另一处说成成功；两处是分别写入的，不是原子事务。
- **完全在本机**：没有账号、服务器或云端同步。日记和开销都写在本机文件里，不会上传。

## 今晚就能写

**前置条件**

- Windows（写账单需要本机安装 WPS Office，使用其中的 WPS 表格，COM 接口 `Ket.Application`）
- Python 3.11 或更新版本（本次验证环境是 3.11.6）

```powershell
git clone https://github.com/pythonwalden/daybook.git
cd daybook

python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

python main.py
```

第一次使用时，请准备一份自己的账单表：默认寻找 `文档\daybook\账单表.xls`。想换路径，可以在**还没有** `~/.diary_app_config.json` 时设置：

```powershell
$env:DAYBOOK_BILL_PATH = 'D:\my-data\账单表.xls'
python main.py
```

或者直接运行，在点击「写日记」时按提示通过文件选择框指定已有表格，程序会把选择记到 `%USERPROFILE%\.diary_app_config.json`。日记会写到所选表格**同目录**的 `日记.txt`。仓库里没有任何真实账单或日记样例文件；请先备份自己的原始账单，再拿一份副本试。

### 跑测试（不需要 WPS）

```powershell
$env:QT_QPA_PLATFORM = 'offscreen'
python -B -m pytest -p no:cacheprovider -m "not integration" -q
# 47 passed, 4 deselected
```

4 个 WPS 集成测试默认跳过，因为它们需要本机 WPS 和一份真实账单副本。想运行它们，先复制一份自己的账单，再用环境变量指定：

```powershell
$env:DAYBOOK_WPS_TEST_BILL = 'D:\my-test\账单表-副本.xls'
python -B -m pytest -p no:cacheprovider -q
```

不加 `-m "not integration"` 时，缺少环境变量的 4 项会被标记为 skipped；没有合成/真实账单时不要强行跑 WPS 测试。

## 它是怎么工作的

```mermaid
flowchart LR
    Q["五个问题 · PySide6 QStackedWidget"] --> C["WriteController"]
    C --> B["Backup · 固定文件名的单份备份"]
    C --> L["bill_logic · 日期 → 行号 / 插入计划"]
    L --> W["BillWriter · WPS COM"]
    C --> D["diary_writer · 渲染 / 同日替换"]
    W --> X[("账单表.xls · 主页 B–E 列")]
    D --> T[("同目录 日记.txt")]
```

| 位置 | 它负责什么 |
|---|---|
| [`src/diary_app/ui/main_window.py`](src/diary_app/ui/main_window.py) | 一个 `QStackedWidget` 管七页：五个问题 → 确认页 → 结果页；维护日期、问答状态和是否等待历史插入确认。 |
| [`src/diary_app/ui/pages.py`](src/diary_app/ui/pages.py) | 四餐行、洗澡选择、快捷消费项、自由文本、确认页的表格与日记预览。 |
| [`src/diary_app/controller.py`](src/diary_app/controller.py) | 编排 **备份 → 读表/规划 → 写入 → 写日记**；账单失败也会尝试写日记，并分别报告两边的结果。 |
| [`src/diary_app/bill_logic.py`](src/diary_app/bill_logic.py) | 纯函数式的写入规划：识别当天行、补历史缺口、必要时插入行，决定写哪些单元格。 |
| [`src/diary_app/bill_writer.py`](src/diary_app/bill_writer.py) | 用独立的 WPS 实例读/写「主页」，避免占用你正开着的 WPS 窗口。 |
| [`src/diary_app/diary_writer.py`](src/diary_app/diary_writer.py) | 把 `DayEntry` 渲染成固定格式的日记；按日期块追加或替换。 |
| [`src/diary_app/models.py`](src/diary_app/models.py) | `DayEntry`、消费行映射、自动记录的喝水/洗澡费用等数据规则。 |

<details>
<summary><b>目录地图</b>（点开）</summary>

```text
daybook/
├─ main.py                    # 启动 PySide6 窗口
├─ requirements.txt
├─ pyproject.toml             # pytest 配置
├─ src/diary_app/
│  ├─ models.py               # DayEntry / 消费项 / 费用常量
│  ├─ bill_logic.py           # 把回答安排到账单日期行
│  ├─ bill_writer.py          # WPS 表格 COM 读取和写入
│  ├─ diary_writer.py         # 日记渲染、同日替换
│  ├─ backup.py               # 写入前备份
│  ├─ controller.py           # 写入流程编排
│  └─ ui/                     # PySide6 界面与暖奶油色 QSS
├─ tests/                     # 47 个常规测试 + 4 个可选 WPS 集成测试
├─ assets/                    # 真实界面截图与横幅
├─ LICENSE                    # MIT
└─ README.md
```

</details>

## 测试与数据

- **47 个常规测试通过**（`pytest -m "not integration"`）：覆盖模型与金额规则、账单行规划、日记渲染/替换、备份、配置、控制器、界面状态和错误日志等。截图/测试用合成日期 2026-12-20 与合成金额。
- **4 个 WPS 集成测试可选**：它们会启动真实 WPS、写的是提供给 `DAYBOOK_WPS_TEST_BILL` 的副本，本次未在无个人账单的环境下执行，所以如实标为未验证。
- **测试与复制**：常规测试用 `tmp_path` / 假控制器，不碰你的 `日记.txt` 和真实账单。仓库没有发布本机原有配置、打包产物、真实日记或账单。
- **配置位置**：`~/.diary_app_config.json` 只保存 `bill_path`；不保存密码、令牌或日记内容。仓库的 `.gitignore` 忽略 `.venv`、缓存、构建产物、本地配置数据等。

## 诚实的边界

- **Windows + WPS** 是写入路径的硬依赖；没有 WPS 时界面可以启动、常规测试可以跑，但不能把账写进表格。
- 账单写入**不是事务**：WPS COM 中途出错可能留下部分修改；代码会先备份，但备份是**固定文件名 `账单表_备份.xls`、每次覆盖的唯一一份**，不是滚动保留五份。第一次写之前请自己再留一份原始表格。
- 日记文件是纯文本 UTF-8；同日写入会整体替换当天段落，不是版本历史。
- 复制粘贴/重跑同一份回答并不幂等：可能重复记账；界面会先给确认页，但最终仍要自己核对。没有撤销栈。
- 写入算法针对现有「主页」结构的账单表：依赖 B–E 列的日期、项目、金额、备注。历史缺口插入行时整行插入，表格后面的公式/日程会随行移动；请只对副本试。
- 这不是 AI 写作或智能记账：**没有 LLM、联网、语音输入、OCR、自动分类或云同步**；五个问题的回答都来自你自己。
- 截图使用 Qt `offscreen` 平台 + 临时配置 + 系统字体配置生成，是真实的 PySide6 控件树；横幅中的纸张、印章与装饰是 HTML/CSS 自制，界面本身没有绘图素材依赖。

## 开发方式

> **本项目为个人作品。开发过程使用 AI 编程助手辅助编码；产品本身不包含 LLM 功能，运行时不会调用外部模型或需要任何 API Key。**

界面截图里的所有姓名、日记、消费金额都是合成示例。代码、测试和 `requirements.txt` 都在这一个仓库里，功能与限制可以直接对照实现复核。

## License

[MIT](LICENSE) © 2026 pythonwalden

如果你也有一个每天想写一点、又不想打开空白表格的念头，欢迎自取、修改成自己的版本。
