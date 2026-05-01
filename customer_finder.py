import os
import requests
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv("DASHSCOPE_API_KEY")


def get_company_candidates(industry: str):
    url = "https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation"

    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }

    prompt = f"""
你是一名B2B销售专家（显示屏行业）。

请帮我列出【{industry}】相关的潜在客户公司。

要求：
1. 列出15家公司
2. 优先真实存在的公司
3. 偏中国市场
4. 每家公司用一行说明（做什么产品）
5. 输出格式：

公司名 - 简要说明
"""

    data = {
        "model": "qwen-turbo",
        "input": {
            "prompt": prompt
        }
    }

    session = requests.Session()
    session.trust_env = False

    response = session.post(url, headers=headers, json=data)
    result = response.json()

    if "output" in result:
        return result["output"]["text"]
    else:
        return str(result)


if __name__ == "__main__":
    industry = input("请输入行业：")
    print("\n正在查找客户...\n")
    result = get_company_candidates(industry)
    print(result)