import pandas as pd
# 读取2019—2024年数据
years = range(2019, 2025)
data_list = []
for year in years:
    file_path = f"../data/raw/china_lithium_exports_{year}.csv"
    year_df = pd.read_csv(file_path)

    data_list.append(year_df)
    print(f"{year}年数据形状：", year_df.shape)
# 合并六年数据
df = pd.concat(data_list, ignore_index=True)
print("六年数据合并完成！")
print("合并后数据形状：", df.shape)
print("年份分布：")
print(df["refYear"].value_counts().sort_index())

print("各年份汇总记录数量：")
print(df.groupby("refYear")["isAggregate"].sum())
print("各年份World记录：")
print(
    df[df["partnerCode"] == 0]
    [["refYear", "partnerCode", "fobvalue", "isAggregate"]]
)

# 提取World汇总记录
world_data = df[df["partnerCode"] == 0].copy()
# 保留年度和出口金额
annual_export = world_data[["refYear", "fobvalue"]].copy()
# 按年份排序
annual_export = annual_export.sort_values("refYear")
print("年度出口金额：")
print(annual_export)

# 计算出口金额（亿美元）
annual_export["出口金额（亿美元）"] = annual_export["fobvalue"] / 100000000
# 计算同比增长率
annual_export["同比增长率（%）"] = (
    annual_export["fobvalue"].pct_change() * 100
)
print("年度出口规模与增长情况：")
print(annual_export[[
    "refYear",
    "出口金额（亿美元）",
    "同比增长率（%）"
]].round(2))

print("World记录的出口金额和净重量：")
print(
    world_data[
        ["refYear", "fobvalue", "netWgt", "isNetWgtEstimated"]
    ]
)
# 计算平均出口单价
world_data["平均出口单价（美元/千克）"] = (
    world_data["fobvalue"] / world_data["netWgt"]
)
print("年度出口金额、净重量及平均出口单价：")
print(
    world_data[
        ["refYear", "fobvalue", "netWgt", "平均出口单价（美元/千克）"]
    ].round(2)
)

# 筛选非汇总的目的国明细数据
partner_data = df[
    (df["partnerCode"] != 0) &
    (df["isAggregate"] == False)
].copy()
# 统计各年净重量估算情况
weight_check = partner_data.groupby("refYear").agg(
    目的国记录数=("partnerCode", "count"),
    净重量估算记录数=("isNetWgtEstimated", "sum")
)
weight_check["净重量估算比例（%）"] = (
    weight_check["净重量估算记录数"] /
    weight_check["目的国记录数"] * 100
)
print(weight_check.round(2))

# 按年份汇总各目的国的出口金额和净重量
partner_summary = partner_data.groupby("refYear").agg(
    目的国出口金额合计=("fobvalue", "sum"),
    目的国净重量合计=("netWgt", "sum")
)

# 提取 World 汇总记录
world_summary = world_data.set_index("refYear")[
    ["fobvalue", "netWgt"]
]
# 合并两组数据进行比较
comparison = partner_summary.join(world_summary)
comparison["出口金额差异"] = (
    comparison["目的国出口金额合计"] - comparison["fobvalue"]
)
comparison["净重量差异"] = (
    comparison["目的国净重量合计"] - comparison["netWgt"]
)
print(comparison.round(2))

import requests
# 获取 UN Comtrade 官方伙伴国家和地区代码表，填补国家名称
url = "https://comtradeapi.un.org/files/v1/app/reference/partnerAreas.json"
response = requests.get(url)
print("状态码：", response.status_code)
partner_reference = response.json()
print("数据结构：", partner_reference.keys())
print("示例数据：", partner_reference["results"][:3])
# 将官方参考数据转换为 DataFrame
partner_reference_df = pd.DataFrame(
    partner_reference["results"]
)
print("参考表形状：", partner_reference_df.shape)
print(
    partner_reference_df[
        ["PartnerCode", "PartnerDesc", "isGroup"]
    ].head(10)
)
# 统计是否属于区域集团
print(
    partner_reference_df["isGroup"].value_counts()
)
# 查看区域集团记录
print(
    partner_reference_df[
        partner_reference_df["isGroup"] == True
    ][["PartnerCode", "PartnerDesc", "isGroup"]]
)

# 提取官方参考表中的国家和地区代码及名称
partner_mapping = partner_reference_df[
    ["PartnerCode", "PartnerDesc"]
]
# 将国家和地区名称合并到目的国数据
partner_data = partner_data.merge(
    partner_mapping,
    left_on="partnerCode",
    right_on="PartnerCode",
    how="left"
)
# 检查合并结果
print("合并后数据形状：", partner_data.shape)
print(
    partner_data[
        ["partnerCode", "PartnerDesc"]
    ].head(10)
)
print(
    "仍然缺失的目的国名称数量：",
    partner_data["PartnerDesc"].isnull().sum()
)
# 按目的国汇总六年出口金额
country_export = partner_data.groupby(
    ["partnerCode", "PartnerDesc"]
)["fobvalue"].sum().reset_index()
# 按出口金额从高到低排序
country_export = country_export.sort_values(
    "fobvalue", ascending=False
)
# 查看出口金额排名前10的市场
print("2019—2024年出口金额排名前10的目的国或地区：")
print(country_export.head(10).round(2))
# 计算六年出口总金额
total_export = country_export["fobvalue"].sum()
# 计算各目的国出口金额占比
country_export["市场份额（%）"] = (
    country_export["fobvalue"] / total_export * 100
)
# 查看前10名及其市场份额
print(
    country_export[
        ["PartnerDesc", "fobvalue", "市场份额（%）"]
    ].head(10).round(2)
)
# 前五大市场合计份额
top5_share = country_export.head(5)["市场份额（%）"].sum()
# 前十大市场合计份额
top10_share = country_export.head(10)["市场份额（%）"].sum()
print("前五大市场合计份额：", round(top5_share, 2), "%")
print("前十大市场合计份额：", round(top10_share, 2), "%")

# 提取累计出口额排名前10的目的国代码
top10_codes = country_export.head(10)["partnerCode"]
# 筛选这10个市场在各年份的出口记录
top10_data = partner_data[
    partner_data["partnerCode"].isin(top10_codes)
].copy()
# 按年份和目的国汇总出口金额
top10_trend = top10_data.pivot_table(
    index="PartnerDesc",
    columns="refYear",
    values="fobvalue",
    aggfunc="sum"
)
# 换算为亿美元
top10_trend = top10_trend / 100000000
print("前十大出口市场年度出口金额（亿美元）：")
print(top10_trend.round(2))

# 按年份和目的国汇总出口金额
annual_market = partner_data.groupby(
    ["refYear", "PartnerDesc"]
)["fobvalue"].sum().reset_index()
# 按年份和出口金额排序
annual_market_sorted = annual_market.sort_values(
    ["refYear", "fobvalue"],
    ascending=[True, False]
)
# 提取每年出口金额排名前五的市场，并计算合计出口额
annual_top5 = annual_market_sorted.groupby(
    "refYear"
).head(5).groupby("refYear")["fobvalue"].sum()
# 计算每年的出口总额
annual_total = annual_market.groupby(
    "refYear"
)["fobvalue"].sum()
# 汇总计算结果
annual_concentration = pd.DataFrame({
    "前五大市场出口金额": annual_top5,
    "年度出口总额": annual_total
})
# 计算前五大市场份额
annual_concentration["前五大市场份额（%）"] = (
    annual_concentration["前五大市场出口金额"] /
    annual_concentration["年度出口总额"] * 100
)
print("各年度前五大出口市场集中度：")
print(annual_concentration.round(2))

# 保存年度市场集中度分析结果
annual_concentration.to_csv(
    "../data/processed/annual_market_concentration.csv",
    encoding="utf-8-sig"
)