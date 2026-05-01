import os
import requests
import datetime
import tkinter as tk
from tkinter import messagebox, scrolledtext
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv("DASHSCOPE_API_KEY")


def clean_text(text: str) -> str:
    text = text.replace("**", "")
    text = text.replace("#", "")
    return text.strip()


def sales_agent(company: str):
    url = "https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation"

    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }

    prompt = f"""
你是一名资深ToB销售专家（显示屏行业）。

现在我要开发这个公司：{company}

请用真实销售视角，详细输出：

一、公司类型
说明该公司属于OEM、Tier1还是供应商，并解释原因。

二、是否需要显示屏
分析该公司是否会用到段码屏或TFT，并说明原因。

三、需求场景
列出该公司在哪些产品中会用到显示屏。

四、推荐产品方向
建议卖段码屏、TFT还是显示模组，并说明理由。

五、销售切入策略
告诉我应该找哪些岗位，如何获取联系方式，初期怎么推进关系。

六、开发话术
写一段可以直接用于微信或电话沟通的话术。

要求：
不要使用Markdown符号。
不要用表格。
表达清晰，内容具体，像真实销售能直接用。
"""

    data = {
        "model": "qwen-turbo",
        "input": {
            "prompt": prompt
        }
    }

    session = requests.Session()
    session.trust_env = False

    response = session.post(
        url,
        headers=headers,
        json=data,
        timeout=60
    )

    result = response.json()

    if "output" in result:
        return clean_text(result["output"]["text"])
    else:
        return str(result)


def run_agent():
    company = entry.get().strip()

    if not company:
        messagebox.showwarning("提示", "请输入公司名称")
        return

    output_box.delete("1.0", tk.END)
    output_box.insert(tk.END, "正在分析，请稍等...\n")
    root.update()

    try:
        result = sales_agent(company)

        output_box.delete("1.0", tk.END)
        output_box.insert(tk.END, result)

        now = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        file_name = f"{company}_分析_{now}.txt"

        with open(file_name, "w", encoding="utf-8") as f:
            f.write(result)

        messagebox.showinfo("完成", f"分析完成，已保存到：{file_name}")

    except Exception as e:
        output_box.delete("1.0", tk.END)
        output_box.insert(tk.END, str(e))
        messagebox.showerror("错误", "运行出错，请查看结果框中的报错信息")


root = tk.Tk()
root.title("骏成销售Agent")
root.geometry("900x700")

title = tk.Label(root, text="ToB销售公司分析Agent", font=("Microsoft YaHei", 18, "bold"))
title.pack(pady=15)

frame = tk.Frame(root)
frame.pack(pady=10)

label = tk.Label(frame, text="请输入公司名称：", font=("Microsoft YaHei", 12))
label.pack(side=tk.LEFT)

entry = tk.Entry(frame, width=35, font=("Microsoft YaHei", 12))
entry.pack(side=tk.LEFT, padx=10)

button = tk.Button(frame, text="开始分析", font=("Microsoft YaHei", 12), command=run_agent)
button.pack(side=tk.LEFT)

output_box = scrolledtext.ScrolledText(root, width=100, height=32, font=("Microsoft YaHei", 11))
output_box.pack(padx=20, pady=20)

root.mainloop()