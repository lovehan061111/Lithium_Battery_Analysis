import pandas as pd

global_export = pd.read_csv("../data/raw/global_export_data.csv")
reporter_ref = pd.read_csv("../data/raw/reporter_reference.csv")
global_export = global_export.merge(
    reporter_ref,
    on="reporterCode",
    how="left"
)
global_export = global_export.rename(
    columns={"text": "reporter_name"}
)
print("数据规模：", global_export.shape)
print("未匹配报告方数量：", global_export["reporter_name"].isna().sum())
print("重复记录数：", global_export.duplicated(
    ["reporterCode", "period"]
).sum())
print("出口金额缺失数：", global_export["primaryValue"].isna().sum())
print("报告方数量：", global_export["reporterCode"].nunique())
print("各年份记录数：")
print(global_export.groupby("period")["reporterCode"].nunique())

global_export["export_value"] = (
    global_export["primaryValue"] / 100000000
)
annual_ranking = global_export.sort_values(
    ["period", "export_value"],
    ascending=[True, False]
).copy()
annual_ranking["rank"] = (
    annual_ranking.groupby("period").cumcount() + 1
)
print("各年份出口额前十的经济体：")
print(
    annual_ranking.groupby("period").head(10)[
        ["period", "reporter_name", "export_value", "rank"]
    ]
)
print("\n中国历年出口排名：")
print(
    annual_ranking[
        annual_ranking["reporter_name"] == "China"
    ][["period", "export_value", "rank"]]
)

top5_reporters = (
    global_export.groupby("reporter_name")["export_value"]
    .sum()
    .sort_values(ascending=False)
    .head(5)
)
print("六年累计出口额前五的经济体：")
print(top5_reporters)

top5_data = global_export[
    global_export["reporter_name"].isin(top5_reporters.index)
]

export_comparison = top5_data.pivot(
    index="period",
    columns="reporter_name",
    values="export_value"
)
print("五大出口经济体年度出口额对比（亿美元）：")
print(export_comparison.round(2))

growth_comparison = export_comparison.pct_change() * 100
print("五大出口经济体年度出口额同比增长率（%）：")
print(growth_comparison.round(2))

annual_total = global_export.groupby("period")["export_value"].sum()
export_share = export_comparison.div(annual_total, axis=0) * 100
print("五大出口经济体占已报告出口额合计的比例（%）：")
print(export_share.round(2))

top5_ranking = annual_ranking[
    annual_ranking["reporter_name"].isin(top5_reporters.index)
]
ranking_comparison = top5_ranking.pivot(
    index="period",
    columns="reporter_name",
    values="rank"
)
print("五大出口经济体全球年度排名：")
print(ranking_comparison)