# batch_query.py
import requests
import time

# 定义需要要比较的基因和脑区 (使用Allen图谱的标准缩写)
genes = ["Crh", "Avp", "Oxt"]
regions = ["BST", "PVH", "CEA"] # BST=BNST, PVH=PVN, CEA=CeA

print("正在调用本地 API 生成表达矩阵，请稍候...\n")

# 打印 Markdown 表格表头
header = "| 基因 | " + " | ".join(regions) + " |"
print(header)
print("|------|" + "|".join(["------" for _ in regions]) + "|")

# 遍历查询并生成表格行
for gene in genes:
    row = f"| **{gene}** |"
    for region in regions:
        # 调用你刚才启动的 FastAPI
        url = f"http://localhost:8000/expression?gene={gene}&region={region}"
        try:
            response = requests.get(url).json()
            if response["status"] == "success":
                energy = response["data"]["expression_energy"]
                row += f" {energy:.2f} |" # 保留两位小数
            else:
                row += " N/A |"
        except:
            row += " Error |"
        time.sleep(0.1) # 稍微停顿，防止请求过快
    print(row)
