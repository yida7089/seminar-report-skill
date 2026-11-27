"""用模拟的企业年度数据演示 Excel 和 Stata 合并、双重差分回归及图表导出。"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from linearmodels.panel import PanelOLS


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "模拟示例"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(2022)
    # 每个模拟地区有四家企业。政策在地区层面实施。
    firms = pd.DataFrame({"firm": np.arange(1001, 1097)})
    firms["region"] = (firms["firm"] - 1001) // 4
    firms["treated"] = (firms["region"] < 12).astype(int)
    years = pd.DataFrame({"year": range(2018, 2026)})
    data = firms.merge(years, how="cross")
    effect = data["treated"] * (data["year"] >= 2022)
    firm_baseline = rng.uniform(1.0, 4.0, len(firms))
    mean = firm_baseline[data["firm"] - 1001] + 0.15 * (data["year"] - 2018) + 1.5 * effect
    data["entities"] = rng.poisson(mean)

    firms.to_excel(OUT / "模拟企业名单.xlsx", index=False)
    data[["firm", "year", "entities"]].to_stata(
        OUT / "模拟境外实体数.dta", write_index=False, version=118
    )
    registry = pd.read_excel(OUT / "模拟企业名单.xlsx")
    annual = pd.read_stata(OUT / "模拟境外实体数.dta")
    panel = annual.merge(registry, on="firm", how="left", validate="many_to_one", indicator=True)
    if not panel["_merge"].eq("both").all() or panel.duplicated(["firm", "year"]).any():
        raise ValueError("检查企业匹配与企业年度唯一性")
    panel = panel.drop(columns="_merge").set_index(["firm", "year"]).sort_index()
    panel["did"] = panel["treated"] * (panel.index.get_level_values("year") >= 2022)
    model = PanelOLS(panel["entities"], panel[["did"]], entity_effects=True, time_effects=True)
    fit = model.fit(cov_type="clustered", clusters=panel[["region"]])
    table = pd.DataFrame({
        "估计系数": fit.params, "地区聚类标准误": fit.std_errors,
        "置信区间下限": fit.conf_int().iloc[:, 0], "置信区间上限": fit.conf_int().iloc[:, 1],
        "观测数": fit.nobs, "地区数": panel["region"].nunique(),
    })
    means = panel.reset_index().pivot_table(index="year", columns="treated", values="entities")
    # 同期进入、完整平衡面板：可用两组的前后均值变化独立核对回归系数。
    gap = means[1] - means[0]
    manual = gap[gap.index >= 2022].mean() - gap[gap.index < 2022].mean()
    np.testing.assert_allclose(fit.params["did"], manual, atol=1e-9)
    with pd.ExcelWriter(OUT / "模拟回归结果.xlsx", engine="openpyxl") as writer:
        table.to_excel(writer, sheet_name="模拟双重差分")
        means.rename(columns={0: "比较组", 1: "试点组"}).to_excel(writer, sheet_name="分组年度均值")
    plt.rcParams["font.family"] = ["Microsoft YaHei", "DejaVu Sans"]
    fig, ax = plt.subplots(figsize=(7.2, 4.2), layout="constrained")
    for group, label in [(0, "比较组"), (1, "试点组")]:
        ax.plot(means.index, means[group], marker="o", label=label)
    ax.axvline(2021.5, color="gray", linestyle="--", label="2022 年开始模拟试点")
    ax.set(title="模拟企业的境外实体数量", xlabel="年份", ylabel="每家企业平均境外实体数")
    ax.legend(frameon=False)
    fig.savefig(OUT / "模拟分组趋势.png", dpi=160)
    plt.close(fig)
    print(f"模拟样本 {fit.nobs} 条；DID 系数 {fit.params['did']:.4f}，已通过均值差核对。")
    print(f"Excel、Stata 数据和趋势图已保存到 {OUT}")


if __name__ == "__main__":
    main()
