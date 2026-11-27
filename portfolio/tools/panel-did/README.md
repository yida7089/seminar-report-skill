# 金融面板实证工作台

从模拟的企业名单和企业年度数据开始，演示 Excel 与 Stata 合并、企业和年份键检查，以及带企业和年份固定效应的双重差分。标准误聚类到模拟试点地区，系数与两组前后均值差交叉核对。

Python 3.14 环境中，从本目录运行。

```sh
python -m pip install -r requirements.txt
python scripts/panel_demo.py
```

在 `output/模拟示例/` 查看模拟原始数据、回归结果工作簿与分组趋势图。重复运行会覆盖这四份示例输出。中文图表可使用系统的 Microsoft YaHei。数据为固定随机种子生成，政策同年实施。趋势图展示原始分组均值，真实试点可另做事件研究。
