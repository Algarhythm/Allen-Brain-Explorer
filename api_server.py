# api_server.py
from fastapi import FastAPI
from allensdk.api.queries.rma_api import RmaApi
from allensdk.core.mouse_connectivity_cache import MouseConnectivityCache
import os

# 创建一个 API 实例，这部分配置会自动生成极具科技感的接口文档
app = FastAPI(
    title="Allen Brain Atlas Explorer API",
    description="用于查询基因在特定脑区表达能量的API（可供大模型 GPTs Action 调用）",
    version="1.0.0"
)

# 初始化 AllenSDK 工具
rma = RmaApi()
mcc = MouseConnectivityCache(manifest_file=os.path.join("allen_cache", "manifest.json"))
structure_tree = mcc.get_structure_tree()

@app.get("/expression", summary="查询单基因单脑区表达")
def get_gene_expression(gene: str, region: str):
    """
    输入基因缩写（如 Crh）和脑区缩写（如 CEA），返回原位杂交表达能量。
    """
    # 步骤 1：将用户输入的脑区缩写转换为 Allen 图谱对应的 ID
    # （注：大模型可能输入大小写不一的缩写，这里做大写容错处理）
    region_upper = region.upper()
    try:
        region_info = structure_tree.get_structures_by_acronym([region_upper])
        if not region_info:
            return {"status": "error", "message": f"找不到脑区缩写: {region_upper}"}
        region_id = region_info[0]['id']
    except Exception as e:
        return {"status": "error", "message": str(e)}

    # 步骤 2：查询该基因的实验数据集 ID (SectionDataSet)
    # 首字母大写（Allen图谱基因命名规范，如 Crh）
    gene_formatted = gene.capitalize() 
    
    datasets = rma.model_query(
        model='SectionDataSet',
        # criteria 语法：找产品类别1或12（小鼠原位杂交），并且基因名匹配
        criteria=f"[failed$eq'false'],products[id$in1,12],genes[acronym$eq'{gene_formatted}']"
    )
    
    if not datasets:
        return {"status": "error", "message": f"找不到基因 {gene_formatted} 的有效原位杂交数据"}
        
    # 取第一个有效实验的 ID
    dataset_id = datasets[0]['id']

    # 步骤 3：根据 实验ID 和 脑区ID，查询最终的“表达能量 (Expression Energy)”
    unionize_data = rma.model_query(
        model='StructureUnionize',
        criteria=f"[section_data_set_id$eq{dataset_id}],[structure_id$eq{region_id}]"
    )

    if not unionize_data:
        return {"status": "error", "message": f"暂无 {gene_formatted} 在 {region_upper} 脑区的具体表达量数据"}

    # 提取核心生物学指标（能量与密度）
    expression_energy = unionize_data[0]['expression_energy']
    expression_density = unionize_data[0]['expression_density']

    # 步骤 4：组装成大模型 (GPT) 容易理解的 JSON 格式返回
    return {
        "status": "success",
        "data": {
            "gene": gene_formatted,
            "region": region_upper,
            "region_id": region_id,
            "dataset_id": dataset_id,
            "expression_energy": round(expression_energy, 4), # 保留4位小数
            "expression_density": round(expression_density, 4)
        }
    }
