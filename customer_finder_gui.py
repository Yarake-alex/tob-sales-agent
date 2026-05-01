import csv
import os
import requests
import datetime
import threading
import tkinter as tk
from tkinter import messagebox, scrolledtext, ttk
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv("DASHSCOPE_API_KEY")
DB_FILE = "customer_db.csv"
CONTACTS_FILE = "contacts.csv"
CONTACT_FIELDS = ["公司名称", "联系人姓名", "职位", "部门", "电话", "微信", "邮箱",
                       "联系人类型", "来源", "备注", "创建时间", "更新时间"]

FOLLOWUPS_FILE = "followups.csv"
FOLLOWUP_FIELDS = ["公司名称", "联系人姓名", "跟进日期", "跟进方式", "跟进内容",
                   "客户反馈", "下一步计划", "下次跟进时间", "跟进人", "备注",
                   "创建时间", "更新时间"]


def init_db():
    if not os.path.exists(DB_FILE):
        with open(DB_FILE, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow([
                "公司名称", "状态", "行业", "需求场景", "推荐产品",
                "切入策略", "备注", "创建时间", "更新时间"
            ])


def read_existing_companies():
    init_db()
    companies = set()
    with open(DB_FILE, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            name = row.get("公司名称", "").strip()
            if name:
                companies.add(name)
    return companies


def add_company(name, status="已查找", industry="", need="", product="", strategy="", note=""):
    init_db()
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    rows = []
    exists = False

    with open(DB_FILE, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row["公司名称"] == name:
                row["状态"] = status
                row["行业"] = industry or row["行业"]
                row["需求场景"] = need or row["需求场景"]
                row["推荐产品"] = product or row["推荐产品"]
                row["切入策略"] = strategy or row["切入策略"]
                row["备注"] = note or row["备注"]
                row["更新时间"] = now
                exists = True
            rows.append(row)

    if not exists:
        rows.append({
            "公司名称": name,
            "状态": status,
            "行业": industry,
            "需求场景": need,
            "推荐产品": product,
            "切入策略": strategy,
            "备注": note,
            "创建时间": now,
            "更新时间": now
        })

    with open(DB_FILE, "w", newline="", encoding="utf-8-sig") as f:
        fieldnames = [
            "公司名称", "状态", "行业", "需求场景", "推荐产品",
            "切入策略", "备注", "创建时间", "更新时间"
        ]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def clean_text(text):
    return text.replace("**", "").replace("#", "").replace("|", "").strip()


def call_qwen(prompt):
    url = "https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation"

    headers = {
        "Authorization": "Bearer " + API_KEY,
        "Content-Type": "application/json"
    }

    data = {
        "model": "qwen-turbo",
        "input": {"prompt": prompt}
    }

    session = requests.Session()
    session.trust_env = False

    response = session.post(url, headers=headers, json=data, timeout=90)
    result = response.json()

    if "output" in result:
        return clean_text(result["output"]["text"])
    return str(result)


def find_customers(industry):
    existing = read_existing_companies()
    existing_text = "\n".join(existing)

    prompt = f"""
你是一名资深ToB销售专家，熟悉显示屏、车载显示、工业控制、智能家电、医疗设备、汽车电子行业。

现在我要开发行业：{industry}

以下公司已经查找过、保存过或合作过，请不要推荐：
{existing_text}

请重新找出20家新的潜在客户公司。

输出格式必须严格如下：

1. 公司名称：XXX公司
公司简介：一句话说明它做什么

2. 公司名称：XXX公司
公司简介：一句话说明它做什么

要求：
不要使用Markdown符号。
不要用表格。
必须是真实存在的中国市场相关公司。
不要推荐已出现过的公司。
"""

    return call_qwen(prompt)


def deep_analyze(company):
    prompt = f"""
你是一名资深ToB销售专家，专注显示屏、液晶模组、段码屏、VA屏、TFT屏、车载显示模组销售。

现在我要开发这家公司：{company}

请进行深度销售分析：

一、公司基本判断
二、是否适合作为显示屏客户
三、可能需求场景
四、推荐切入产品
五、关键对接岗位
六、联系方式获取路径
七、销售切入策略
八、开发话术

要求：
不要使用Markdown符号。
不要用表格。
内容具体，像销售实际能用。
"""

    return call_qwen(prompt)


def run_find():
    industry = industry_entry.get().strip()
    if not industry:
        messagebox.showwarning("提示", "请输入行业")
        return

    output_box.delete("1.0", tk.END)
    company_list.delete(0, tk.END)
    output_box.insert(tk.END, "正在查找20家新客户，请稍等...\n")
    find_button.config(state=tk.DISABLED)

    def task():
        try:
            result = find_customers(industry)

            output_box.delete("1.0", tk.END)
            output_box.insert(tk.END, result)

            for line in result.splitlines():
                line = line.strip()
                if "公司名称：" in line:
                    company = line.split("公司名称：")[-1].strip()
                    if company:
                        add_company(company, status="已查找", industry=industry)

            refresh_listbox()
            messagebox.showinfo("完成", "已查找20家公司，并写入客户数据库")

        except Exception as e:
            output_box.delete("1.0", tk.END)
            output_box.insert(tk.END, str(e))
            messagebox.showerror("错误", "查找失败")

        finally:
            find_button.config(state=tk.NORMAL)

    threading.Thread(target=task).start()


def run_deep_analyze():
    selection = company_list.curselection()
    if not selection:
        messagebox.showwarning("提示", "请先点击左侧公司名称")
        return

    company = company_list.get(selection[0])

    output_box.delete("1.0", tk.END)
    output_box.insert(tk.END, f"正在深度分析：{company}，请稍等...\n")
    analyze_button.config(state=tk.DISABLED)

    def task():
        try:
            result = deep_analyze(company)
            output_box.delete("1.0", tk.END)
            output_box.insert(tk.END, result)

            now = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            file_name = f"{company}_深度分析_{now}.txt"
            with open(file_name, "w", encoding="utf-8") as f:
                f.write(result)

            messagebox.showinfo("完成", f"深度分析已保存：{file_name}")

        except Exception as e:
            output_box.delete("1.0", tk.END)
            output_box.insert(tk.END, str(e))
            messagebox.showerror("错误", "深度分析失败")

        finally:
            analyze_button.config(state=tk.NORMAL)

    threading.Thread(target=task).start()


def save_current_company():
    selection = company_list.curselection()
    if not selection:
        messagebox.showwarning("提示", "请先选择公司")
        return

    company = company_list.get(selection[0])
    industry = industry_entry.get().strip()
    analysis = output_box.get("1.0", tk.END).strip()

    add_company(
        name=company,
        status="已保存",
        industry=industry,
        need="见深度分析文本",
        product="见深度分析文本",
        strategy="见深度分析文本",
        note=analysis[:500]
    )

    refresh_listbox()
    messagebox.showinfo("完成", f"{company} 已保存到客户数据库")


def mark_cooperated():
    selection = company_list.curselection()
    if not selection:
        messagebox.showwarning("提示", "请先选择公司")
        return

    company = company_list.get(selection[0])
    industry = industry_entry.get().strip()

    add_company(
        name=company,
        status="已合作",
        industry=industry,
        note="已合作客户，后续查找不再推荐"
    )

    refresh_listbox()
    messagebox.showinfo("完成", f"{company} 已标记为已合作")


def edit_customer():
    selection = company_list.curselection()
    if not selection:
        messagebox.showwarning("提示", "请先选择公司")
        return

    company = company_list.get(selection[0])

    rows = load_all_companies()
    row_data = None
    for row in rows:
        if row["公司名称"] == company:
            row_data = row
            break

    if not row_data:
        messagebox.showerror("错误", "未找到该公司数据")
        return

    fieldnames = ["公司名称", "状态", "行业", "需求场景", "推荐产品", "切入策略", "备注", "创建时间", "更新时间"]
    win = tk.Toplevel(root)
    win.title(f"编辑客户 - {company}")
    win.geometry("520x480")

    fields = ["公司名称", "状态", "行业", "需求场景", "推荐产品", "切入策略"]
    entries = {}

    for i, field in enumerate(fields):
        tk.Label(win, text=field, font=("Microsoft YaHei", 11)).grid(
            row=i, column=0, sticky="e", padx=10, pady=4)
        if field == "状态":
            var = tk.StringVar(value=row_data.get(field, ""))
            combo = ttk.Combobox(win, textvariable=var,
                                 values=["已查找", "已保存", "已合作"],
                                 state="readonly", width=38)
            combo.grid(row=i, column=1, padx=10, pady=4)
            entries[field] = var
        else:
            entry = tk.Entry(win, width=40, font=("Microsoft YaHei", 11))
            entry.insert(0, row_data.get(field, ""))
            entry.grid(row=i, column=1, padx=10, pady=4)
            entries[field] = entry

    tk.Label(win, text="备注", font=("Microsoft YaHei", 11)).grid(
        row=len(fields), column=0, sticky="ne", padx=10, pady=4)
    note_text = tk.Text(win, width=38, height=5, font=("Microsoft YaHei", 10))
    note_text.insert("1.0", row_data.get("备注", ""))
    note_text.grid(row=len(fields), column=1, padx=10, pady=4)

    def save():
        new_name = entries["公司名称"].get().strip()
        if not new_name:
            messagebox.showwarning("提示", "公司名称不能为空", parent=win)
            return

        now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        all_rows = load_all_companies()
        for r in all_rows:
            if r["公司名称"] == company:
                r["公司名称"] = new_name
                r["状态"] = entries["状态"].get()
                r["行业"] = entries["行业"].get().strip()
                r["需求场景"] = entries["需求场景"].get().strip()
                r["推荐产品"] = entries["推荐产品"].get().strip()
                r["切入策略"] = entries["切入策略"].get().strip()
                r["备注"] = note_text.get("1.0", tk.END).strip()
                r["更新时间"] = now
                break

        with open(DB_FILE, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(all_rows)

        win.destroy()
        refresh_listbox()
        messagebox.showinfo("完成", "客户资料已更新")

    btn_frame = tk.Frame(win)
    btn_frame.grid(row=len(fields) + 1, column=0, columnspan=2, pady=12)

    tk.Button(btn_frame, text="保存", font=("Microsoft YaHei", 11),
              width=8, command=save).pack(side=tk.LEFT, padx=10)
    tk.Button(btn_frame, text="取消", font=("Microsoft YaHei", 11),
              width=8, command=win.destroy).pack(side=tk.LEFT, padx=10)


def delete_customer():
    selection = company_list.curselection()
    if not selection:
        messagebox.showwarning("提示", "请先选择公司")
        return

    company = company_list.get(selection[0])

    if not messagebox.askyesno("确认删除",
                               f"确定要从客户数据库中删除「{company}」吗？\n此操作不可恢复。"):
        return

    fieldnames = ["公司名称", "状态", "行业", "需求场景", "推荐产品", "切入策略", "备注", "创建时间", "更新时间"]
    rows = [r for r in load_all_companies() if r["公司名称"] != company]

    with open(DB_FILE, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    refresh_listbox()
    messagebox.showinfo("完成", f"已删除 {company}")


def open_db_notice():
    messagebox.showinfo(
        "客户数据库",
        f"数据库文件在当前目录：{DB_FILE}\n可以用Excel打开查看和编辑。"
    )


def load_all_companies():
    init_db()
    rows = []
    with open(DB_FILE, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(row)
    return rows


def refresh_listbox():
    keyword = search_var.get().strip().lower()
    status_filter = filter_var.get()

    all_rows = load_all_companies()

    company_list.delete(0, tk.END)
    for row in all_rows:
        name = row.get("公司名称", "")
        status = row.get("状态", "")
        industry = row.get("行业", "")
        note = row.get("备注", "")

        if status_filter != "全部" and status != status_filter:
            continue

        if keyword:
            if (keyword not in name.lower()
                    and keyword not in industry.lower()
                    and keyword not in note.lower()):
                continue

        company_list.insert(tk.END, name)


def on_filter_change(*args):
    refresh_listbox()


def init_contacts_db():
    if not os.path.exists(CONTACTS_FILE):
        with open(CONTACTS_FILE, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(CONTACT_FIELDS)


def load_contacts(company):
    init_contacts_db()
    rows = []
    with open(CONTACTS_FILE, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row.get("公司名称", "").strip() == company.strip():
                rows.append(row)
    return rows


def add_contact_to_db(company, name, position="", dept="", phone="", wechat="",
                      email="", contact_type="", source="", note=""):
    init_contacts_db()
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    all_rows = []
    found = False
    try:
        with open(CONTACTS_FILE, "r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for row in reader:
                clean = {k: row.get(k, "") for k in CONTACT_FIELDS}
                if clean["公司名称"].strip() == company.strip() and clean["联系人姓名"].strip() == name.strip():
                    clean["职位"] = position
                    clean["部门"] = dept
                    clean["电话"] = phone
                    clean["微信"] = wechat
                    clean["邮箱"] = email
                    clean["联系人类型"] = contact_type
                    clean["来源"] = source
                    clean["备注"] = note
                    clean["更新时间"] = now
                    found = True
                all_rows.append(clean)
    except Exception as e:
        raise RuntimeError(f"读取联系人文件失败: {e}")

    if not found:
        all_rows.append({
            "公司名称": company.strip(),
            "联系人姓名": name.strip(),
            "职位": position,
            "部门": dept,
            "电话": phone,
            "微信": wechat,
            "邮箱": email,
            "联系人类型": contact_type,
            "来源": source,
            "备注": note,
            "创建时间": now,
            "更新时间": now
        })

    try:
        with open(CONTACTS_FILE, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=CONTACT_FIELDS)
            writer.writeheader()
            writer.writerows(all_rows)
    except Exception as e:
        raise RuntimeError(f"写入联系人文件失败: {e}")


def delete_contact_from_db(company, name):
    init_contacts_db()
    rows = []
    try:
        with open(CONTACTS_FILE, "r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for row in reader:
                clean = {k: row.get(k, "") for k in CONTACT_FIELDS}
                if not (clean["公司名称"].strip() == company.strip() and clean["联系人姓名"].strip() == name.strip()):
                    rows.append(clean)
    except Exception as e:
        raise RuntimeError(f"读取联系人文件失败: {e}")

    try:
        with open(CONTACTS_FILE, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=CONTACT_FIELDS)
            writer.writeheader()
            writer.writerows(rows)
    except Exception as e:
        raise RuntimeError(f"写入联系人文件失败: {e}")


def init_followups_db():
    if not os.path.exists(FOLLOWUPS_FILE):
        with open(FOLLOWUPS_FILE, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(FOLLOWUP_FIELDS)


def load_followups(company):
    init_followups_db()
    rows = []
    with open(FOLLOWUPS_FILE, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row.get("公司名称", "").strip() == company.strip():
                rows.append(row)
    rows.sort(key=lambda r: r.get("跟进日期", ""), reverse=True)
    return rows


def add_followup_to_db(company, contact_name, followup_date, method,
                       content, feedback, next_plan, next_followup_date,
                       follower, notes, created_at=None):
    init_followups_db()
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    all_rows = []

    try:
        with open(FOLLOWUPS_FILE, "r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for row in reader:
                clean = {k: row.get(k, "") for k in FOLLOWUP_FIELDS}
                if created_at and clean["公司名称"].strip() == company.strip() and clean["创建时间"].strip() == created_at.strip():
                    clean["公司名称"] = company.strip()
                    clean["联系人姓名"] = contact_name.strip()
                    clean["跟进日期"] = followup_date
                    clean["跟进方式"] = method
                    clean["跟进内容"] = content
                    clean["客户反馈"] = feedback
                    clean["下一步计划"] = next_plan
                    clean["下次跟进时间"] = next_followup_date
                    clean["跟进人"] = follower
                    clean["备注"] = notes
                    clean["更新时间"] = now
                all_rows.append(clean)
    except Exception as e:
        raise RuntimeError(f"读取跟进记录文件失败: {e}")

    if not created_at or not any(
        r["公司名称"].strip() == company.strip() and r["创建时间"].strip() == created_at.strip()
        for r in all_rows
    ):
        all_rows.append({
            "公司名称": company.strip(),
            "联系人姓名": contact_name.strip(),
            "跟进日期": followup_date,
            "跟进方式": method,
            "跟进内容": content,
            "客户反馈": feedback,
            "下一步计划": next_plan,
            "下次跟进时间": next_followup_date,
            "跟进人": follower,
            "备注": notes,
            "创建时间": now,
            "更新时间": now
        })

    try:
        with open(FOLLOWUPS_FILE, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=FOLLOWUP_FIELDS)
            writer.writeheader()
            writer.writerows(all_rows)
    except Exception as e:
        raise RuntimeError(f"写入跟进记录文件失败: {e}")


def delete_followup_from_db(company, created_at):
    init_followups_db()
    rows = []
    try:
        with open(FOLLOWUPS_FILE, "r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for row in reader:
                clean = {k: row.get(k, "") for k in FOLLOWUP_FIELDS}
                if not (clean["公司名称"].strip() == company.strip() and clean["创建时间"].strip() == created_at.strip()):
                    rows.append(clean)
    except Exception as e:
        raise RuntimeError(f"读取跟进记录文件失败: {e}")

    try:
        with open(FOLLOWUPS_FILE, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=FOLLOWUP_FIELDS)
            writer.writeheader()
            writer.writerows(rows)
    except Exception as e:
        raise RuntimeError(f"写入跟进记录文件失败: {e}")


current_company = ""
current_contacts = []  # 当前公司筛选出的联系人原始数据，与 contacts_listbox 按下标一一对应
current_followups = []  # 当前公司跟进记录，与 followups_listbox 按下标一一对应


def on_company_select(event):
    global current_company
    sel = company_list.curselection()
    if sel:
        current_company = company_list.get(sel[0]).strip()
    else:
        current_company = ""
    refresh_contacts()
    refresh_followups()


def refresh_contacts():
    global current_contacts
    contacts_listbox.delete(0, tk.END)
    current_contacts = []
    if not current_company:
        contacts_label.config(text="联系人 — 未选中公司")
        return
    contacts_label.config(text=f"联系人 — {current_company}")
    contacts = load_contacts(current_company)
    for c in contacts:
        name = c.get("联系人姓名", "")
        pos = c.get("职位", "")
        phone = c.get("电话", "")
        wechat = c.get("微信", "")
        ctype = c.get("联系人类型", "")
        source = c.get("来源", "")
        display = f"联系人：{name} | 职位：{pos} | 电话：{phone} | 微信：{wechat} | 类型：{ctype} | 来源：{source}"
        current_contacts.append(c)
        contacts_listbox.insert(tk.END, display)


def add_contact_dialog():
    if not current_company:
        messagebox.showwarning("提示", "请先选择客户公司")
        return

    company = current_company  # 强制固定：来自左侧选中的公司，防止保存时全局变量被改变

    win = tk.Toplevel(root)
    win.title("新增联系人")
    win.geometry("500x480")
    win.transient(root)
    win.grab_set()

    entries = {}
    row_idx = 0

    tk.Label(win, text="公司名称", font=("Microsoft YaHei", 11)).grid(
        row=row_idx, column=0, sticky="e", padx=10, pady=4)
    tk.Label(win, text=company, font=("Microsoft YaHei", 11, "bold"),
             fg="#1a5a9c").grid(row=row_idx, column=1, sticky="w", padx=12, pady=4)
    row_idx += 1

    text_fields = ["联系人姓名", "职位", "部门", "电话", "微信", "邮箱"]
    for field in text_fields:
        tk.Label(win, text=field, font=("Microsoft YaHei", 11)).grid(
            row=row_idx, column=0, sticky="e", padx=10, pady=4)
        entry = tk.Entry(win, width=35, font=("Microsoft YaHei", 11))
        entry.grid(row=row_idx, column=1, padx=10, pady=4)
        entries[field] = entry
        row_idx += 1

    tk.Label(win, text="联系人类型", font=("Microsoft YaHei", 11)).grid(
        row=row_idx, column=0, sticky="e", padx=10, pady=4)
    type_var = tk.StringVar()
    type_combo = ttk.Combobox(win, textvariable=type_var,
                              values=["决策人", "技术对接", "采购", "其他"],
                              state="readonly", width=32)
    type_combo.grid(row=row_idx, column=1, padx=10, pady=4)
    row_idx += 1

    tk.Label(win, text="来源", font=("Microsoft YaHei", 11)).grid(
        row=row_idx, column=0, sticky="e", padx=10, pady=4)
    source_var = tk.StringVar()
    source_combo = ttk.Combobox(win, textvariable=source_var,
                                values=["天眼查", "展会", "客户介绍", "电话拜访", "其他"],
                                state="readonly", width=32)
    source_combo.grid(row=row_idx, column=1, padx=10, pady=4)
    row_idx += 1

    tk.Label(win, text="备注", font=("Microsoft YaHei", 11)).grid(
        row=row_idx, column=0, sticky="ne", padx=10, pady=4)
    note_text = tk.Text(win, width=33, height=4, font=("Microsoft YaHei", 10))
    note_text.grid(row=row_idx, column=1, padx=10, pady=4)
    row_idx += 1

    def save():
        name = entries["联系人姓名"].get().strip()
        if not name:
            messagebox.showwarning("提示", "联系人姓名不能为空", parent=win)
            return
        try:
            add_contact_to_db(
                company=company,
                name=name,
                position=entries["职位"].get().strip(),
                dept=entries["部门"].get().strip(),
                phone=entries["电话"].get().strip(),
                wechat=entries["微信"].get().strip(),
                email=entries["邮箱"].get().strip(),
                contact_type=type_var.get(),
                source=source_var.get(),
                note=note_text.get("1.0", tk.END).strip()
            )
        except Exception as e:
            messagebox.showerror("保存失败", str(e), parent=win)
            return
        win.destroy()
        refresh_contacts()
        messagebox.showinfo("完成", "联系人已添加")

    btn_frame = tk.Frame(win)
    btn_frame.grid(row=row_idx, column=0, columnspan=2, pady=12)
    tk.Button(btn_frame, text="保存", font=("Microsoft YaHei", 11),
              width=8, command=save).pack(side=tk.LEFT, padx=10)
    tk.Button(btn_frame, text="取消", font=("Microsoft YaHei", 11),
              width=8, command=win.destroy).pack(side=tk.LEFT, padx=10)


def edit_contact_dialog():
    if not current_company:
        messagebox.showwarning("提示", "请先在左侧选择公司")
        return

    sel = contacts_listbox.curselection()
    if not sel:
        messagebox.showwarning("提示", "请先选择要编辑的联系人")
        return

    index = sel[0]
    row_data = current_contacts[index]
    company = current_company  # 强制固定

    win = tk.Toplevel(root)
    win.title(f"编辑联系人 - {row_data.get('联系人姓名', '')}")
    win.geometry("500x480")
    win.transient(root)
    win.grab_set()

    entries = {}
    row_idx = 0

    tk.Label(win, text="公司名称", font=("Microsoft YaHei", 11)).grid(
        row=row_idx, column=0, sticky="e", padx=10, pady=4)
    tk.Label(win, text=company, font=("Microsoft YaHei", 11, "bold"),
             fg="#1a5a9c").grid(row=row_idx, column=1, sticky="w", padx=12, pady=4)
    row_idx += 1

    text_fields = ["联系人姓名", "职位", "部门", "电话", "微信", "邮箱"]
    for field in text_fields:
        tk.Label(win, text=field, font=("Microsoft YaHei", 11)).grid(
            row=row_idx, column=0, sticky="e", padx=10, pady=4)
        entry = tk.Entry(win, width=35, font=("Microsoft YaHei", 11))
        entry.insert(0, row_data.get(field, ""))
        entry.grid(row=row_idx, column=1, padx=10, pady=4)
        entries[field] = entry
        row_idx += 1

    tk.Label(win, text="联系人类型", font=("Microsoft YaHei", 11)).grid(
        row=row_idx, column=0, sticky="e", padx=10, pady=4)
    type_var = tk.StringVar(value=row_data.get("联系人类型", ""))
    type_combo = ttk.Combobox(win, textvariable=type_var,
                              values=["决策人", "技术对接", "采购", "其他"],
                              state="readonly", width=32)
    type_combo.grid(row=row_idx, column=1, padx=10, pady=4)
    row_idx += 1

    tk.Label(win, text="来源", font=("Microsoft YaHei", 11)).grid(
        row=row_idx, column=0, sticky="e", padx=10, pady=4)
    source_var = tk.StringVar(value=row_data.get("来源", ""))
    source_combo = ttk.Combobox(win, textvariable=source_var,
                                values=["天眼查", "展会", "客户介绍", "电话拜访", "其他"],
                                state="readonly", width=32)
    source_combo.grid(row=row_idx, column=1, padx=10, pady=4)
    row_idx += 1

    tk.Label(win, text="备注", font=("Microsoft YaHei", 11)).grid(
        row=row_idx, column=0, sticky="ne", padx=10, pady=4)
    note_text = tk.Text(win, width=33, height=4, font=("Microsoft YaHei", 10))
    note_text.insert("1.0", row_data.get("备注", ""))
    note_text.grid(row=row_idx, column=1, padx=10, pady=4)
    row_idx += 1

    def save():
        name = entries["联系人姓名"].get().strip()
        if not name:
            messagebox.showwarning("提示", "联系人姓名不能为空", parent=win)
            return
        try:
            old_name = row_data.get("联系人姓名", "").strip()
            if name != old_name:
                delete_contact_from_db(company, old_name)
            add_contact_to_db(
                company=company,
                name=name,
                position=entries["职位"].get().strip(),
                dept=entries["部门"].get().strip(),
                phone=entries["电话"].get().strip(),
                wechat=entries["微信"].get().strip(),
                email=entries["邮箱"].get().strip(),
                contact_type=type_var.get(),
                source=source_var.get(),
                note=note_text.get("1.0", tk.END).strip()
            )
        except Exception as e:
            messagebox.showerror("保存失败", str(e), parent=win)
            return
        win.destroy()
        refresh_contacts()
        messagebox.showinfo("完成", "联系人已更新")

    btn_frame = tk.Frame(win)
    btn_frame.grid(row=row_idx, column=0, columnspan=2, pady=12)
    tk.Button(btn_frame, text="保存", font=("Microsoft YaHei", 11),
              width=8, command=save).pack(side=tk.LEFT, padx=10)
    tk.Button(btn_frame, text="取消", font=("Microsoft YaHei", 11),
              width=8, command=win.destroy).pack(side=tk.LEFT, padx=10)


def delete_contact_confirm():
    if not current_company:
        messagebox.showwarning("提示", "请先选择客户公司")
        return

    sel = contacts_listbox.curselection()
    if not sel:
        messagebox.showwarning("提示", "请先选择要删除的联系人")
        return

    index = sel[0]
    row_data = current_contacts[index]
    contact_name = row_data.get("联系人姓名", "")

    if not messagebox.askyesno("确认删除",
                               f"确定要删除联系人「{contact_name}」吗？\n此操作不可恢复。"):
        return

    delete_contact_from_db(current_company, contact_name)
    refresh_contacts()
    messagebox.showinfo("完成", f"已删除联系人 {contact_name}")


def refresh_followups():
    global current_followups
    followups_listbox.delete(0, tk.END)
    current_followups = []
    if not current_company:
        followups_label.config(text="跟进记录 — 未选中公司")
        return
    followups_label.config(text=f"跟进记录 — {current_company}")
    records = load_followups(current_company)
    for r in records:
        date = r.get("跟进日期", "")
        method = r.get("跟进方式", "")
        name = r.get("联系人姓名", "") or "无"
        follower = r.get("跟进人", "")
        content = r.get("跟进内容", "")
        summary = content[:40] + "..." if len(content) > 40 else content
        display = f"{date} | {method} | 联系人：{name} | 跟进人：{follower} | {summary}"
        current_followups.append(r)
        followups_listbox.insert(tk.END, display)


def add_followup_dialog():
    if not current_company:
        messagebox.showwarning("提示", "请先选择客户公司")
        return

    company = current_company

    win = tk.Toplevel(root)
    win.title("新增跟进记录")
    win.geometry("550x600")
    win.transient(root)
    win.grab_set()

    entries = {}
    row_idx = 0

    tk.Label(win, text="公司名称", font=("Microsoft YaHei", 11)).grid(
        row=row_idx, column=0, sticky="e", padx=10, pady=4)
    tk.Label(win, text=company, font=("Microsoft YaHei", 11, "bold"),
             fg="#1a5a9c").grid(row=row_idx, column=1, sticky="w", padx=12, pady=4)
    row_idx += 1

    # 联系人姓名 - Combobox from current contacts
    contact_names = ["无"]
    if current_company:
        contacts = load_contacts(current_company)
        contact_names += [c.get("联系人姓名", "") for c in contacts if c.get("联系人姓名", "").strip()]

    tk.Label(win, text="联系人姓名", font=("Microsoft YaHei", 11)).grid(
        row=row_idx, column=0, sticky="e", padx=10, pady=4)
    contact_var = tk.StringVar()
    contact_combo = ttk.Combobox(win, textvariable=contact_var, values=contact_names, width=32)
    contact_combo.grid(row=row_idx, column=1, padx=10, pady=4)
    row_idx += 1

    tk.Label(win, text="跟进日期", font=("Microsoft YaHei", 11)).grid(
        row=row_idx, column=0, sticky="e", padx=10, pady=4)
    date_entry = tk.Entry(win, width=35, font=("Microsoft YaHei", 11))
    date_entry.insert(0, datetime.datetime.now().strftime("%Y-%m-%d"))
    date_entry.grid(row=row_idx, column=1, padx=10, pady=4)
    row_idx += 1

    tk.Label(win, text="跟进方式", font=("Microsoft YaHei", 11)).grid(
        row=row_idx, column=0, sticky="e", padx=10, pady=4)
    method_var = tk.StringVar()
    method_combo = ttk.Combobox(win, textvariable=method_var,
                                values=["电话", "微信", "邮件", "拜访", "其他"],
                                state="readonly", width=32)
    method_combo.grid(row=row_idx, column=1, padx=10, pady=4)
    row_idx += 1

    tk.Label(win, text="跟进内容", font=("Microsoft YaHei", 11)).grid(
        row=row_idx, column=0, sticky="ne", padx=10, pady=4)
    content_text = tk.Text(win, width=33, height=4, font=("Microsoft YaHei", 10))
    content_text.grid(row=row_idx, column=1, padx=10, pady=4)
    row_idx += 1

    tk.Label(win, text="客户反馈", font=("Microsoft YaHei", 11)).grid(
        row=row_idx, column=0, sticky="ne", padx=10, pady=4)
    feedback_text = tk.Text(win, width=33, height=3, font=("Microsoft YaHei", 10))
    feedback_text.grid(row=row_idx, column=1, padx=10, pady=4)
    row_idx += 1

    tk.Label(win, text="下一步计划", font=("Microsoft YaHei", 11)).grid(
        row=row_idx, column=0, sticky="ne", padx=10, pady=4)
    next_plan_text = tk.Text(win, width=33, height=3, font=("Microsoft YaHei", 10))
    next_plan_text.grid(row=row_idx, column=1, padx=10, pady=4)
    row_idx += 1

    tk.Label(win, text="下次跟进时间", font=("Microsoft YaHei", 11)).grid(
        row=row_idx, column=0, sticky="e", padx=10, pady=4)
    next_date_entry = tk.Entry(win, width=35, font=("Microsoft YaHei", 11))
    next_date_entry.grid(row=row_idx, column=1, padx=10, pady=4)
    row_idx += 1

    tk.Label(win, text="跟进人", font=("Microsoft YaHei", 11)).grid(
        row=row_idx, column=0, sticky="e", padx=10, pady=4)
    follower_entry = tk.Entry(win, width=35, font=("Microsoft YaHei", 11))
    follower_entry.grid(row=row_idx, column=1, padx=10, pady=4)
    row_idx += 1

    tk.Label(win, text="备注", font=("Microsoft YaHei", 11)).grid(
        row=row_idx, column=0, sticky="ne", padx=10, pady=4)
    notes_text = tk.Text(win, width=33, height=2, font=("Microsoft YaHei", 10))
    notes_text.grid(row=row_idx, column=1, padx=10, pady=4)
    row_idx += 1

    def save():
        followup_date = date_entry.get().strip()
        method = method_var.get()
        if not followup_date:
            messagebox.showwarning("提示", "跟进日期不能为空", parent=win)
            return
        if not method:
            messagebox.showwarning("提示", "请选择跟进方式", parent=win)
            return
        try:
            add_followup_to_db(
                company=company,
                contact_name=contact_var.get().strip(),
                followup_date=followup_date,
                method=method,
                content=content_text.get("1.0", tk.END).strip(),
                feedback=feedback_text.get("1.0", tk.END).strip(),
                next_plan=next_plan_text.get("1.0", tk.END).strip(),
                next_followup_date=next_date_entry.get().strip(),
                follower=follower_entry.get().strip(),
                notes=notes_text.get("1.0", tk.END).strip()
            )
        except Exception as e:
            messagebox.showerror("保存失败", str(e), parent=win)
            return
        win.destroy()
        refresh_followups()
        messagebox.showinfo("完成", "跟进记录已添加")

    btn_frame = tk.Frame(win)
    btn_frame.grid(row=row_idx, column=0, columnspan=2, pady=12)
    tk.Button(btn_frame, text="保存", font=("Microsoft YaHei", 11),
              width=8, command=save).pack(side=tk.LEFT, padx=10)
    tk.Button(btn_frame, text="取消", font=("Microsoft YaHei", 11),
              width=8, command=win.destroy).pack(side=tk.LEFT, padx=10)


def edit_followup_dialog():
    if not current_company:
        messagebox.showwarning("提示", "请先在左侧选择公司")
        return

    sel = followups_listbox.curselection()
    if not sel:
        messagebox.showwarning("提示", "请先选择要编辑的跟进记录")
        return

    index = sel[0]
    row_data = current_followups[index]
    company = current_company

    win = tk.Toplevel(root)
    win.title("编辑跟进记录")
    win.geometry("550x600")
    win.transient(root)
    win.grab_set()

    row_idx = 0

    tk.Label(win, text="公司名称", font=("Microsoft YaHei", 11)).grid(
        row=row_idx, column=0, sticky="e", padx=10, pady=4)
    tk.Label(win, text=company, font=("Microsoft YaHei", 11, "bold"),
             fg="#1a5a9c").grid(row=row_idx, column=1, sticky="w", padx=12, pady=4)
    row_idx += 1

    contact_names = ["无"]
    if current_company:
        contacts = load_contacts(current_company)
        contact_names += [c.get("联系人姓名", "") for c in contacts if c.get("联系人姓名", "").strip()]

    tk.Label(win, text="联系人姓名", font=("Microsoft YaHei", 11)).grid(
        row=row_idx, column=0, sticky="e", padx=10, pady=4)
    contact_var = tk.StringVar(value=row_data.get("联系人姓名", ""))
    contact_combo = ttk.Combobox(win, textvariable=contact_var, values=contact_names, width=32)
    contact_combo.grid(row=row_idx, column=1, padx=10, pady=4)
    row_idx += 1

    tk.Label(win, text="跟进日期", font=("Microsoft YaHei", 11)).grid(
        row=row_idx, column=0, sticky="e", padx=10, pady=4)
    date_entry = tk.Entry(win, width=35, font=("Microsoft YaHei", 11))
    date_entry.insert(0, row_data.get("跟进日期", ""))
    date_entry.grid(row=row_idx, column=1, padx=10, pady=4)
    row_idx += 1

    tk.Label(win, text="跟进方式", font=("Microsoft YaHei", 11)).grid(
        row=row_idx, column=0, sticky="e", padx=10, pady=4)
    method_var = tk.StringVar(value=row_data.get("跟进方式", ""))
    method_combo = ttk.Combobox(win, textvariable=method_var,
                                values=["电话", "微信", "邮件", "拜访", "其他"],
                                state="readonly", width=32)
    method_combo.grid(row=row_idx, column=1, padx=10, pady=4)
    row_idx += 1

    tk.Label(win, text="跟进内容", font=("Microsoft YaHei", 11)).grid(
        row=row_idx, column=0, sticky="ne", padx=10, pady=4)
    content_text = tk.Text(win, width=33, height=4, font=("Microsoft YaHei", 10))
    content_text.insert("1.0", row_data.get("跟进内容", ""))
    content_text.grid(row=row_idx, column=1, padx=10, pady=4)
    row_idx += 1

    tk.Label(win, text="客户反馈", font=("Microsoft YaHei", 11)).grid(
        row=row_idx, column=0, sticky="ne", padx=10, pady=4)
    feedback_text = tk.Text(win, width=33, height=3, font=("Microsoft YaHei", 10))
    feedback_text.insert("1.0", row_data.get("客户反馈", ""))
    feedback_text.grid(row=row_idx, column=1, padx=10, pady=4)
    row_idx += 1

    tk.Label(win, text="下一步计划", font=("Microsoft YaHei", 11)).grid(
        row=row_idx, column=0, sticky="ne", padx=10, pady=4)
    next_plan_text = tk.Text(win, width=33, height=3, font=("Microsoft YaHei", 10))
    next_plan_text.insert("1.0", row_data.get("下一步计划", ""))
    next_plan_text.grid(row=row_idx, column=1, padx=10, pady=4)
    row_idx += 1

    tk.Label(win, text="下次跟进时间", font=("Microsoft YaHei", 11)).grid(
        row=row_idx, column=0, sticky="e", padx=10, pady=4)
    next_date_entry = tk.Entry(win, width=35, font=("Microsoft YaHei", 11))
    next_date_entry.insert(0, row_data.get("下次跟进时间", ""))
    next_date_entry.grid(row=row_idx, column=1, padx=10, pady=4)
    row_idx += 1

    tk.Label(win, text="跟进人", font=("Microsoft YaHei", 11)).grid(
        row=row_idx, column=0, sticky="e", padx=10, pady=4)
    follower_entry = tk.Entry(win, width=35, font=("Microsoft YaHei", 11))
    follower_entry.insert(0, row_data.get("跟进人", ""))
    follower_entry.grid(row=row_idx, column=1, padx=10, pady=4)
    row_idx += 1

    tk.Label(win, text="备注", font=("Microsoft YaHei", 11)).grid(
        row=row_idx, column=0, sticky="ne", padx=10, pady=4)
    notes_text = tk.Text(win, width=33, height=2, font=("Microsoft YaHei", 10))
    notes_text.insert("1.0", row_data.get("备注", ""))
    notes_text.grid(row=row_idx, column=1, padx=10, pady=4)
    row_idx += 1

    def save():
        followup_date = date_entry.get().strip()
        method = method_var.get()
        if not followup_date:
            messagebox.showwarning("提示", "跟进日期不能为空", parent=win)
            return
        if not method:
            messagebox.showwarning("提示", "请选择跟进方式", parent=win)
            return
        try:
            add_followup_to_db(
                company=company,
                contact_name=contact_var.get().strip(),
                followup_date=followup_date,
                method=method,
                content=content_text.get("1.0", tk.END).strip(),
                feedback=feedback_text.get("1.0", tk.END).strip(),
                next_plan=next_plan_text.get("1.0", tk.END).strip(),
                next_followup_date=next_date_entry.get().strip(),
                follower=follower_entry.get().strip(),
                notes=notes_text.get("1.0", tk.END).strip(),
                created_at=row_data.get("创建时间", "")
            )
        except Exception as e:
            messagebox.showerror("保存失败", str(e), parent=win)
            return
        win.destroy()
        refresh_followups()
        messagebox.showinfo("完成", "跟进记录已更新")

    btn_frame = tk.Frame(win)
    btn_frame.grid(row=row_idx, column=0, columnspan=2, pady=12)
    tk.Button(btn_frame, text="保存", font=("Microsoft YaHei", 11),
              width=8, command=save).pack(side=tk.LEFT, padx=10)
    tk.Button(btn_frame, text="取消", font=("Microsoft YaHei", 11),
              width=8, command=win.destroy).pack(side=tk.LEFT, padx=10)


def delete_followup_confirm():
    if not current_company:
        messagebox.showwarning("提示", "请先选择客户公司")
        return

    sel = followups_listbox.curselection()
    if not sel:
        messagebox.showwarning("提示", "请先选择要删除的跟进记录")
        return

    index = sel[0]
    row_data = current_followups[index]
    followup_date = row_data.get("跟进日期", "")
    contact_name = row_data.get("联系人姓名", "") or "无"

    if not messagebox.askyesno("确认删除",
                               f"确定要删除跟进记录吗？\n日期：{followup_date}\n联系人：{contact_name}\n此操作不可恢复。"):
        return

    delete_followup_from_db(current_company, row_data.get("创建时间", ""))
    refresh_followups()
    messagebox.showinfo("完成", "已删除跟进记录")


def show_followup_detail(event=None):
    if event is None:
        sel = followups_listbox.curselection()
        if not sel:
            messagebox.showwarning("提示", "请先选择要查看的跟进记录")
            return
        index = sel[0]
    else:
        sel = followups_listbox.curselection()
        if not sel:
            return
        index = sel[0]

    row = current_followups[index]

    def v(key):
        val = row.get(key, "").strip()
        return val if val else "未填写"

    lines = [
        f"公司名称：{v('公司名称')}",
        f"跟进日期：{v('跟进日期')}",
        f"跟进方式：{v('跟进方式')}",
        f"联系人：{v('联系人姓名')}",
        f"跟进人：{v('跟进人')}",
        f"跟进内容：{v('跟进内容')}",
        f"客户反馈：{v('客户反馈')}",
        f"下一步计划：{v('下一步计划')}",
        f"下次跟进时间：{v('下次跟进时间')}",
        f"备注：{v('备注')}",
    ]

    win = tk.Toplevel(root)
    win.title("跟进记录详情")
    win.geometry("520x460")
    win.transient(root)
    win.grab_set()

    for i, line in enumerate(lines):
        tk.Label(win, text=line, font=("Microsoft YaHei", 11),
                 anchor="w", justify="left").pack(fill=tk.X, padx=20, pady=3)

    tk.Button(win, text="关闭", font=("Microsoft YaHei", 11),
              width=8, command=win.destroy).pack(pady=12)


root = tk.Tk()
root.title("ToB销售客户查找与客户管理Agent")
root.geometry("1200x800")

init_db()
init_contacts_db()
init_followups_db()

title = tk.Label(root, text="ToB销售客户查找与客户管理Agent", font=("Microsoft YaHei", 18, "bold"))
title.pack(pady=12)

top_frame = tk.Frame(root)
top_frame.pack(pady=5)

tk.Label(top_frame, text="行业：", font=("Microsoft YaHei", 12)).pack(side=tk.LEFT)

industry_entry = tk.Entry(top_frame, width=35, font=("Microsoft YaHei", 12))
industry_entry.pack(side=tk.LEFT, padx=8)
industry_entry.insert(0, "车载显示")

find_button = tk.Button(top_frame, text="查找20家新公司", font=("Microsoft YaHei", 12), command=run_find)
find_button.pack(side=tk.LEFT, padx=6)

analyze_button = tk.Button(top_frame, text="深度分析选中公司", font=("Microsoft YaHei", 12), command=run_deep_analyze)
analyze_button.pack(side=tk.LEFT, padx=6)

save_button = tk.Button(top_frame, text="保存公司资料", font=("Microsoft YaHei", 12), command=save_current_company)
save_button.pack(side=tk.LEFT, padx=6)

cooperate_button = tk.Button(top_frame, text="标记已合作", font=("Microsoft YaHei", 12), command=mark_cooperated)
cooperate_button.pack(side=tk.LEFT, padx=6)

edit_button = tk.Button(top_frame, text="编辑客户", font=("Microsoft YaHei", 12), command=edit_customer)
edit_button.pack(side=tk.LEFT, padx=6)

delete_button = tk.Button(top_frame, text="删除客户", font=("Microsoft YaHei", 12), command=delete_customer)
delete_button.pack(side=tk.LEFT, padx=6)

db_button = tk.Button(top_frame, text="数据库位置", font=("Microsoft YaHei", 12), command=open_db_notice)
db_button.pack(side=tk.LEFT, padx=6)

main_frame = tk.Frame(root)
main_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=10)

left_frame = tk.Frame(main_frame)
left_frame.pack(side=tk.LEFT, fill=tk.Y)

tk.Label(left_frame, text="客户公司列表", font=("Microsoft YaHei", 12, "bold")).pack()

search_var = tk.StringVar()
search_var.trace_add("write", on_filter_change)
search_entry = tk.Entry(left_frame, textvariable=search_var, width=30,
                        font=("Microsoft YaHei", 10))
search_entry.pack(pady=3)

filter_var = tk.StringVar(value="全部")
filter_combo = ttk.Combobox(left_frame, textvariable=filter_var,
                            values=["全部", "已查找", "已保存", "已合作"],
                            state="readonly", width=28, font=("Microsoft YaHei", 10))
filter_combo.pack(pady=3)
filter_combo.bind("<<ComboboxSelected>>", on_filter_change)

company_list = tk.Listbox(left_frame, width=35, height=32, font=("Microsoft YaHei", 10))
company_list.pack(fill=tk.Y)
company_list.bind("<<ListboxSelect>>", on_company_select)
company_list.exportselection = False

right_frame = tk.Frame(main_frame)
right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10)

tk.Label(right_frame, text="分析结果", font=("Microsoft YaHei", 12, "bold")).pack()

output_box = scrolledtext.ScrolledText(right_frame, width=105, height=24, font=("Microsoft YaHei", 10))
output_box.pack(fill=tk.BOTH, expand=True)

ttk.Separator(right_frame, orient="horizontal").pack(fill=tk.X, pady=5)

notebook = ttk.Notebook(right_frame, height=280)
notebook.pack(side=tk.BOTTOM, fill=tk.X)

# Tab 0: 联系人
contacts_tab = tk.Frame(notebook)
notebook.add(contacts_tab, text="联系人")

contacts_header = tk.Frame(contacts_tab)
contacts_header.pack(fill=tk.X, pady=(0, 3))

contacts_label = tk.Label(contacts_header, text="联系人 — 未选中公司",
                          font=("Microsoft YaHei", 11, "bold"))
contacts_label.pack(side=tk.LEFT)

contacts_btn_frame = tk.Frame(contacts_header)
contacts_btn_frame.pack(side=tk.RIGHT)
tk.Button(contacts_btn_frame, text="新增联系人", font=("Microsoft YaHei", 10),
          command=add_contact_dialog).pack(side=tk.LEFT, padx=2)
tk.Button(contacts_btn_frame, text="编辑联系人", font=("Microsoft YaHei", 10),
          command=edit_contact_dialog).pack(side=tk.LEFT, padx=2)
tk.Button(contacts_btn_frame, text="删除联系人", font=("Microsoft YaHei", 10),
          command=delete_contact_confirm).pack(side=tk.LEFT, padx=2)

contacts_listbox = tk.Listbox(contacts_tab, width=105, height=10,
                              font=("Microsoft YaHei", 10),
                              exportselection=False, selectmode=tk.SINGLE)
contacts_listbox.pack(fill=tk.BOTH, expand=True)

# Tab 1: 跟进记录
followups_tab = tk.Frame(notebook)
notebook.add(followups_tab, text="跟进记录")

followups_header = tk.Frame(followups_tab)
followups_header.pack(fill=tk.X, pady=(0, 3))

followups_label = tk.Label(followups_header, text="跟进记录 — 未选中公司",
                           font=("Microsoft YaHei", 11, "bold"))
followups_label.pack(side=tk.LEFT)

followups_btn_frame = tk.Frame(followups_header)
followups_btn_frame.pack(side=tk.RIGHT)
tk.Button(followups_btn_frame, text="查看详情", font=("Microsoft YaHei", 10),
          command=show_followup_detail).pack(side=tk.LEFT, padx=2)
tk.Button(followups_btn_frame, text="新增跟进", font=("Microsoft YaHei", 10),
          command=add_followup_dialog).pack(side=tk.LEFT, padx=2)
tk.Button(followups_btn_frame, text="编辑跟进", font=("Microsoft YaHei", 10),
          command=edit_followup_dialog).pack(side=tk.LEFT, padx=2)
tk.Button(followups_btn_frame, text="删除跟进", font=("Microsoft YaHei", 10),
          command=delete_followup_confirm).pack(side=tk.LEFT, padx=2)

followups_listbox = tk.Listbox(followups_tab, width=105, height=10,
                               font=("Microsoft YaHei", 10),
                               exportselection=False, selectmode=tk.SINGLE)
followups_listbox.pack(fill=tk.BOTH, expand=True)
followups_listbox.bind("<Double-Button-1>", show_followup_detail)

refresh_listbox()

root.mainloop()