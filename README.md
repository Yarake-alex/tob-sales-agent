# ToB 销售客户挖掘与客户管理 Agent

基于大语言模型的 ToB 销售辅助工具，提供行业客户智能挖掘、客户深度分析、客户库/联系人/跟进记录管理，以及 GUI 可视化操作界面。

## 核心功能

- **行业客户挖掘**：输入行业关键词，调用 LLM 自动生成潜在目标客户列表（公司名称、需求场景、推荐产品、切入策略）
- **客户深度分析**：选中已有客户，AI 分析其业务特征并补充需求场景与切入策略建议
- **客户库管理**：新增、编辑、删除客户信息，支持搜索与筛选
- **联系人管理**：按公司关联联系人，记录职位、电话、微信、邮箱等关键信息
- **跟进记录管理**：按公司记录跟进日期、方式、内容、客户反馈、下一步计划
- **搜索筛选**：按公司名称、行业、状态等条件在客户库中快速筛选
- **GUI 可视化操作**：基于 Tkinter 的桌面端图形界面，分标签页管理客户/联系人/跟进

## 技术栈

- **Python** — 主语言
- **Tkinter** — 桌面 GUI 框架
- **大语言模型 API** — 客户挖掘与智能分析（支持 DashScope / DeepSeek 等）
- **Prompt Engineering** — 结构化提示词驱动 LLM 输出格式化客户信息
- **CSV** — 轻量级本地数据存储
- **Claude Code / ChatGPT** — 辅助开发与代码审查

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置 API Key

```bash
cp .env.example .env
```

编辑 `.env`，填入你的 API Key：

```
DASHSCOPE_API_KEY=your_dashscope_api_key_here
DEEPSEEK_API_KEY=your_deepseek_api_key_here
LLM_PROVIDER=qwen
LLM_MODE=fast
```

### 3. 初始化数据文件

首次运行时程序会自动创建所需的 CSV 数据文件。也可以从示例文件复制：

```bash
cp customer_db.example.csv customer_db.csv
cp contacts.example.csv contacts.csv
cp followups.example.csv followups.csv
```

### 4. 运行

```bash
python main.py          # 命令行交互版本
python customer_finder_gui.py   # GUI 桌面版本
```

## 项目结构

```
├── main.py                    # 命令行入口
├── customer_finder.py         # 客户挖掘核心逻辑
├── customer_finder_gui.py     # GUI 主界面（含客户/联系人/跟进管理）
├── requirements.txt           # Python 依赖
├── .env.example               # 环境变量示例
├── customer_db.example.csv    # 客户库示例数据
├── contacts.example.csv       # 联系人示例数据
├── followups.example.csv      # 跟进记录示例数据
└── .gitignore
```

## 示例数据说明

项目中的 `.example.csv` 文件使用虚构公司及联系人信息，仅供展示字段结构：

- **customer_db.example.csv**：公司名称、状态、行业、需求场景、推荐产品、切入策略、备注
- **contacts.example.csv**：公司名称、联系人姓名、职位、部门、电话、微信、邮箱、联系人类别、来源
- **followups.example.csv**：公司名称、联系人姓名、跟进日期、跟进方式、跟进内容、客户反馈、下一步计划

真实数据文件（`customer_db.csv` / `contacts.csv` / `followups.csv`）已通过 `.gitignore` 排除，不会被提交。

## 项目截图

运行 `python customer_finder_gui.py` 后可见：
- 左侧：客户列表 + 搜索框
- 右侧上方：客户详情编辑区
- 右侧下方 Tab 页：联系人管理 / 跟进记录管理

## 后续优化方向

- [ ] 多模型灵活切换（Qwen / DeepSeek / OpenAI 统一适配层）
- [ ] SQLite 数据库升级（替代 CSV，支持更大数据量）
- [ ] 统计看板（客户行业分布、跟进活跃度、转化漏斗）
- [ ] 报告导出（PDF / Excel 格式客户分析报告）
- [ ] Docker 一键部署
- [ ] Web 化界面（Flask / Streamlit）

## License

MIT
