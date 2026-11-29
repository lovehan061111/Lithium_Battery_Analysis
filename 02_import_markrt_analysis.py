import pandas as pd
import requests
raw_import = pd.read_csv("../data/raw/market_import_data.csv")

# 提取全球进口汇总记录
world_import = raw_import[
    raw_import["partnerCode"] == 0
].copy()
print(world_import.groupby(["market", "refYear"]).size())

# 任务一：重点市场需求分析
annual_import = world_import[
    ["market", "refYear", "primaryValue"]
].copy()
annual_import["import_value"] = (
    annual_import["primaryValue"] / 100000000
)
annual_import = annual_import.sort_values(
    ["market", "refYear"]
)
annual_import["growth_rate"] = (
    annual_import.groupby("market")["import_value"]
    .pct_change() * 100
)
print("重点市场年度进口金额及同比增长率：")
print(annual_import[
    ["market", "refYear", "import_value", "growth_rate"]
].to_string(index=False))

market_summary = annual_import.pivot(
    index="market",
    columns="refYear",
    values="import_value"
)
market_summary["复合年均增长率"] = (
    (market_summary[2024] / market_summary[2019]) ** (1 / 5) - 1
) * 100
market_summary = market_summary.sort_values(
    by=2024,
    ascending=False
)
print(market_summary.round(2))

# 任务二：中国供应地位分析
china_import = raw_import[
    raw_import["partnerCode"] == 156
].copy()
print(china_import.groupby(["market", "refYear"]).size())

# 计算中国供应份额
china_import["china_import_value"] = (
    china_import["primaryValue"] / 100000000
)
supply_share = annual_import.merge(
    china_import[["market", "refYear", "china_import_value"]],
    on=["market", "refYear"],
    how="left"
)
supply_share["china_share"] = (
    supply_share["china_import_value"]
    / supply_share["import_value"] * 100
)
print("中国在重点市场的供应份额：")
print(supply_share[
    ["market", "refYear", "china_import_value", "import_value", "china_share"]
].to_string(index=False))

share_table = supply_share.pivot(
    index="refYear",
    columns="market",
    values="china_share"
)
print("中国在重点市场的年度供应份额（%）：")
print(share_table.round(2))

# 任务三：主要供应国竞争格局
supplier_import = raw_import[
    raw_import["partnerCode"] != 0
].copy()
print("供应国明细数据量：", supplier_import.shape)
print(supplier_import[
    ["market", "refYear", "partnerCode", "partnerISO", "partnerDesc", "primaryValue"]
].head(10).to_string(index=False))

response = requests.get(
    "https://comtradeapi.un.org/files/v1/app/reference/partnerAreas.json"
)
partner_reference = pd.json_normalize(
    response.json()["results"]
)[["PartnerCode", "text"]]
print(partner_reference.head())

supplier_import = supplier_import.merge(
    partner_reference,
    left_on="partnerCode",
    right_on="PartnerCode",
    how="left"
)
supplier_import = supplier_import.rename(
    columns={"text": "supplier_name"}
)
print(supplier_import[
    ["market", "refYear", "supplier_name", "primaryValue"]
].head(10).to_string(index=False))

# 六年累计供应国排名
supplier_summary = supplier_import.groupby(
    ["market", "supplier_name"],
    as_index=False
)["primaryValue"].sum()
supplier_summary["import_value"] = (
    supplier_summary["primaryValue"] / 100000000
)
market_total = world_import.groupby("market")["primaryValue"].sum() / 100000000
supplier_summary["market_share"] = (
    supplier_summary["import_value"]
    / supplier_summary["market"].map(market_total) * 100
)
supplier_summary = supplier_summary.sort_values(
    ["market", "import_value"],
    ascending=[True, False]
)
supplier_summary["rank"] = supplier_summary.groupby(
    "market"
)["import_value"].rank(method="first", ascending=False)
print("2019—2024年各市场累计前三大供应来源：")
print(supplier_summary[
    supplier_summary["rank"] <= 3
][["market", "rank", "supplier_name", "import_value", "market_share"]]
.round(2).to_string(index=False))

focus_suppliers = {
    "Germany": ["China", "Poland", "Hungary"],
    "Rep. of Korea": ["China", "Indonesia", "USA"],
    "USA": ["China", "Rep. of Korea", "Japan"]
}
annual_competitors = supplier_import[
    supplier_import.apply(
        lambda row: row["supplier_name"] in focus_suppliers[row["market"]],
        axis=1
    )
].groupby(
    ["market", "refYear", "supplier_name"],
    as_index=False
)["primaryValue"].sum()
annual_world = world_import.groupby(
    ["market", "refYear"],
    as_index=False
)["primaryValue"].sum()
annual_competitors = annual_competitors.merge(
    annual_world,
    on=["market", "refYear"],
    suffixes=("_supplier", "_total")
)
annual_competitors["market_share"] = (
    annual_competitors["primaryValue_supplier"]
    / annual_competitors["primaryValue_total"] * 100
)
share_trend = annual_competitors.pivot(
    index=["market", "refYear"],
    columns="supplier_name",
    values="market_share"
)
print("主要供应来源年度份额变化（%）：")
print(share_trend.round(2))

# 计算各市场年度供应来源集中度（HHI）
supplier_share = supplier_import.merge(
    annual_world,
    on=["market", "refYear"]
)
supplier_share["share"] = (
    supplier_share["primaryValue_x"]
    / supplier_share["primaryValue_y"] * 100
)
hhi_result = supplier_share.groupby(
    ["market", "refYear"]
)["share"].apply(
    lambda x: (x ** 2).sum()
).reset_index(name="HHI")
print("各市场年度供应来源集中度（HHI）：")
print(hhi_result.pivot(
    index="refYear",
    columns="market",
    values="HHI"
).round(2))

