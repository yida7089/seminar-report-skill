from __future__ import annotations

import csv
import html
import io
import math
from collections import Counter, defaultdict
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import numpy as np


ROOT = Path(__file__).resolve().parent
MARKETS = {
    410: ('韩国', 'KOR', '2014-07'), 579: ('挪威含斯瓦尔巴和扬马延', 'NOR', ''),
    276: ('德国', 'DEU', '2014-06'), 620: ('葡萄牙', 'PRT', ''),
    826: ('英国', 'GBR', '2014-06'), 246: ('芬兰', 'FIN', ''),
    124: ('加拿大', 'CAN', '2014-11'), 152: ('智利', 'CHL', '2015-05'),
    757: ('瑞士含列支敦士登', 'CHE', '2015-11'), 372: ('爱尔兰', 'IRL', ''),
    702: ('新加坡', 'SGP', '2013-02'), 554: ('新西兰', 'NZL', ''),
    458: ('马来西亚', 'MYS', '2015-01'), 208: ('丹麦', 'DNK', ''),
    710: ('南非', 'ZAF', '2015-07'), 752: ('瑞典', 'SWE', ''),
    764: ('泰国', 'THA', '2015-01'), 724: ('西班牙', 'ESP', ''),
}
YEARS = range(2008, 2020)
EVENT = (-4, -3, -2, 0, 1, 2, 3)
POST = tuple(range(4))
BOOTSTRAPS = 9999
BASE_YEAR = -2


def read_csv(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


def csv_bytes(columns, rows):
    stream = io.StringIO(newline='')
    writer = csv.writer(stream)
    writer.writerow(columns)
    writer.writerows(rows)
    return stream.getvalue().encode('utf-8-sig')


def estimate(panel, groups, controls, events=EVENT):
    rng = np.random.default_rng(20261123)
    controls_draw = rng.integers(len(controls), size=(BOOTSTRAPS, len(controls)))
    point = np.zeros(len(events))
    draws = np.zeros((BOOTSTRAPS, len(events)))
    group_sizes = sum(map(len, groups.values()))
    by_cohort = []
    for year, treated in sorted(groups.items()):
        def differences(markets):
            return np.array([[panel[market, year + event] - panel[market, year + BASE_YEAR]
                              for event in events] for market in markets])

        group_change = differences(treated)
        control_change = differences(controls)
        effect = group_change.mean(axis=0) - control_change.mean(axis=0)
        weight = len(treated) / group_sizes
        treated_draw = rng.integers(len(treated), size=(BOOTSTRAPS, len(treated)))
        point += weight * effect
        draws += weight * (group_change[treated_draw].mean(axis=1)
                           - control_change[controls_draw].mean(axis=1))
        by_cohort.extend((year, event, len(treated), float(value)) for event, value in zip(events, effect))
    return point, draws, by_cohort


def interval(point, draws):
    lower, upper = np.quantile(draws, [0.025, 0.975])
    return (float(point), float(lower), float(upper))


def pre_pvalue(point, draws):
    indices = [EVENT.index(e) for e in (-4, -3)]
    centered = draws[:, indices] - point[indices]
    scale = centered.std(axis=0, ddof=1)
    varying = scale > 0
    if not any(varying):
        return None
    score = abs(point[indices][varying] / scale[varying]).max()
    boot = abs(centered[:, varying] / scale[varying]).max(axis=1)
    return float((1 + np.count_nonzero(boot >= score)) / (1 + BOOTSTRAPS))


def main():
    if (ROOT / 'trade_2008.csv').is_file():
        raw = [row for year in YEARS for row in read_csv(ROOT / f'trade_{year}.csv')]
        manifest = read_csv(ROOT / 'queries.csv')
        hs_audit = read_csv(ROOT / 'hs_audit.csv')
    else:
        raw = read_csv(ROOT / '08_HS6明细.csv')
        manifest = read_csv(ROOT / '07_API查询记录.csv')
        hs_audit = read_csv(ROOT / '06_HS编码筛查.csv')
    harmonized = {r['hs6'] for r in hs_audit if r['cross_revision_screen'] == 'keep'}
    stricter = {r['hs6'] for r in hs_audit if r['cross_revision_screen'] == 'keep'
                and r['broader_hs4_scope_flag'] == '0'}
    assert len(harmonized) > 100
    amounts = defaultdict(dict)
    counts = Counter()
    classifications = defaultdict(set)
    for r in raw:
        market, year = int(r['partner']), int(r['year'])
        code = r['hs6']
        amounts_now = amounts[market, year]
        assert market in MARKETS and year in YEARS and len(code) == 6 and code.startswith('85')
        assert code not in amounts_now
        classifications[year].add(r['hs_edition'])
        amounts_now[code] = float(r['usd'])
        counts[market, year] += 1

    assert all(len(val) == 1 for val in classifications.values())
    manifest_keys = {(int(r['partner']), int(r['year'])) for r in manifest}
    assert len(manifest) == len(manifest_keys) == len(counts)
    for row in manifest:
        assert counts[int(row['partner']), int(row['year'])] == int(row['rows_kept'])
        assert 0 < int(row['rows_kept']) <= int(row['response_rows']) < 500
    complete = [m for m in MARKETS if all(counts[m, y] for y in YEARS)]
    incomplete = [m for m in MARKETS if m not in complete]
    controls = [m for m in complete if not MARKETS[m][2]]
    cohorts = {g: [m for m in complete if MARKETS[m][2].startswith(str(g - 1))]
               for g in (2015, 2016)}
    assert len(controls) >= 3 and min(map(len, cohorts.values())) >= 2

    def outcome(threshold, lookback, rate=False, universe=harmonized):
        products = {(m, y): {k for k, v in amounts[m, y].items()
                              if v > 0 and v >= threshold and (universe is None or k in universe)}
                    for m in complete for y in YEARS}
        values = {}
        for m in complete:
            for y in range(min(YEARS) + lookback, max(YEARS) + 1):
                history = set().union(*(products[m, prev] for prev in range(y - lookback, y)))
                entered = len(products[m, y] - history)
                values[m, y] = 100 * entered / (len(universe) - len(history)) if rate else entered
        return values

    main_y = outcome(0, 3)
    point, draws, cohort_rows = estimate(main_y, cohorts, controls)
    key_post = [EVENT.index(i) for i in POST]
    baseline = interval(point[key_post].mean(), draws[:, key_post].mean(axis=1))
    pre_joint = pre_pvalue(point, draws)
    baseline_events = [(event, *interval(value, draws[:, i])) for i, (event, value) in enumerate(zip(EVENT, point))]
    assert point[EVENT.index(BASE_YEAR)] == 0.0
    # Independently recompute a hand-auditable group-by-calendar-year contrast.
    reference_cohort = 2015
    y1 = (sum(main_y[m, reference_cohort] - main_y[m, reference_cohort - 2]
              for m in cohorts[reference_cohort]) / len(cohorts[reference_cohort])
          - sum(main_y[m, reference_cohort] - main_y[m, reference_cohort - 2]
                for m in controls) / len(controls))
    assert math.isclose(y1, next(row[3] for row in cohort_rows if row[:2] == (2015, 0)))

    n_accepted = sum(map(len, cohorts.values())) + len(controls)
    sensitivities = [('基准（3年窗口、正出口）', *baseline, '种', n_accepted, pre_joint)]
    comparisons = [
        ('每年 1,000 美元门槛', outcome(1000, 3), cohorts, controls, '种'),
        ('每年 10,000 美元门槛', outcome(10000, 3), cohorts, controls, '种'),
        ('前一年无正出口', outcome(0, 1), cohorts, controls, '种'),
        ('每百种此前未出口商品的进入数', outcome(0, 3, rate=True), cohorts, controls, '百分点'),
        (f'再剔除可能受范围调整的税目（{len(stricter)}种）', outcome(0, 3, universe=stricter), cohorts, controls, '种'),
        ('直接使用跨年原始编码', outcome(0, 3, universe=None), cohorts, controls, '种'),
        ('剔除同期有中韩、中瑞自贸协定的韩国、瑞士', main_y,
         {g: [i for i in ids if i not in (410, 757)] for g, ids in cohorts.items()}, controls, '种'),
    ]
    for label, y, groups, control, unit in comparisons:
        p, d, _ = estimate(y, groups, control)
        sensitivities.append((label, *interval(p[key_post].mean(), d[:, key_post].mean(axis=1)),
                              unit, sum(map(len, groups.values())) + len(control), pre_pvalue(p, d)))

    leave_out = []
    for market in sorted(controls + [m for group in cohorts.values() for m in group]):
        groups = {g: [m for m in ids if m != market] for g, ids in cohorts.items()}
        control = [m for m in controls if m != market]
        p, d, _ = estimate(main_y, groups, control)
        leave_out.append((MARKETS[market][0], *interval(p[key_post].mean(), d[:, key_post].mean(axis=1))))

    panel_rows = []
    accepted = [m for m in complete if m in controls or any(m in group for group in cohorts.values())]
    for market in sorted(MARKETS):
        name, iso, month = MARKETS[market]
        for year in YEARS:
            state = ('样本期内未设立' if not month else '设立前' if year < int(month[:4])
                     else '授权当年' if year == int(month[:4]) else '授权后完整年度')
            panel_rows.append((market, iso, name, year, month, state, int(market in accepted),
                               counts[market, year], main_y.get((market, year))))

    print(f'rows={len(raw)}; observed market-years={len(manifest)}; complete={len(complete)}; '
          f'controls={len(controls)}; cohorts={{{", ".join(f"{g}: {len(v)}" for g, v in cohorts.items())}}}; '
          f'codes={len(harmonized)}; incomplete={incomplete}; pre_joint={pre_joint}; bootstrap={BOOTSTRAPS}')
    print('EVENTS', baseline_events)
    print('SENSITIVITIES', sensitivities)
    print('LEAVE OUT RANGE', min(x[1] for x in leave_out), max(x[1] for x in leave_out))

    write_package(raw, manifest, hs_audit, panel_rows, baseline_events, cohort_rows, sensitivities, leave_out,
                  len(complete), len(controls), cohorts, incomplete, harmonized, classifications)


def write_package(raw, manifest, hs_audit, panel_rows, baseline_events, cohort_rows,
                  sensitivities, leave_out, complete_n, control_n, cohorts, incomplete, harmonized, classifications):
    tables = {
        '01_双重差分与稳健性.csv': csv_bytes(('规格', '前四完整年平均估计', 'CI下限', 'CI上限', '单位',
                                            '目的地数', '政策前联合检验p'), sensitivities),
        '02_动态效应.csv': csv_bytes(('相对首个完整年份', '估计', '95%点区间下限', '95%点区间上限'), baseline_events),
        '03_分批次DID.csv': csv_bytes(('首个完整年份', '相对期', '处理目的地数', '组别效应'), cohort_rows),
        '04_目的地年度面板.csv': csv_bytes(('UN伙伴代码', 'ISO', '目的地', '年份', '首家授权年月', '政策时期',
                                               '进入主回归', '原始条数', '稳定编码三年窗口新增数'), panel_rows),
        '05_逐一剔除目的地.csv': csv_bytes(('剔除目的地', '估计', '95%区间下限', '95%区间上限'), leave_out),
        '06_HS编码筛查.csv': csv_bytes(hs_audit[0].keys(), (row.values() for row in hs_audit)),
        '07_API查询记录.csv': csv_bytes(manifest[0].keys(), (row.values() for row in manifest)),
        '08_HS6明细.csv': csv_bytes(raw[0].keys(), (row.values() for row in raw)),
    }
    write_report(tables, raw, manifest, baseline_events, sensitivities, leave_out,
                 complete_n, control_n, cohorts, incomplete, len(harmonized), classifications)


def write_report(tables, raw, manifest, baseline_events, sensitivities, leave_out,
                 complete_n, control_n, cohorts, incomplete, product_n, classifications):
    _, effect, lo, hi, _, n, pre = sensitivities[0]
    treated_n = sum(map(len, cohorts.values()))
    min_out = min(leave_out, key=lambda x: x[1])
    max_out = max(leave_out, key=lambda x: x[1])
    width, height = 900, 355
    left, right, top, bottom = 76, 855, 39, 277
    lower = math.floor(min(v[2] for v in baseline_events)) - 1
    upper = math.ceil(max(v[3] for v in baseline_events)) + 1
    y_ticks = np.linspace(lower, upper, 7)

    def x(t):
        return left + (t + 4) * (right - left) / 7

    def y(v):
        return bottom - (v - lower) * (bottom - top) / (upper - lower)

    chart = [f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="政策前后事件研究图，点和95%区间">']
    for value in y_ticks:
        chart.append(f'<line x1="{left}" x2="{right}" y1="{y(value):.1f}" y2="{y(value):.1f}" class="grid"/>'
                     f'<text x="{left - 12}" y="{y(value) + 5:.1f}" text-anchor="end">{value:.1f}</text>')
    chart.append(f'<line x1="{left}" x2="{right}" y1="{y(0):.1f}" y2="{y(0):.1f}" class="zero"/>')
    chart.append(f'<line x1="{x(-1):.1f}" x2="{x(-1):.1f}" y1="{top}" y2="{bottom}" class="authorization"/>')
    for t in range(-4, 4):
        chart.append(f'<text x="{x(t):.1f}" y="{bottom + 29}" text-anchor="middle">'
                     f'{"授权年" if t == -1 else str(t)}</text>')
    for t, estimate_, low, high in baseline_events:
        color = '#3c5277' if t < 0 else '#b95437'
        chart.append(f'<line x1="{x(t):.1f}" x2="{x(t):.1f}" y1="{y(low):.1f}" y2="{y(high):.1f}" '
                     f'stroke="{color}" stroke-width="3"/>'
                     f'<circle cx="{x(t):.1f}" cy="{y(estimate_):.1f}" r="5" fill="{color}">'
                     f'<title>第 {t} 年，{estimate_:+.2f} 种，区间 [{low:+.2f}, {high:+.2f}]</title></circle>')
    chart.append(f'<text x="{(left + right) / 2:.1f}" y="{height - 7}" text-anchor="middle">'
                 '距首个完整年份的时间（年）</text></svg>')
    rows = ''.join(f'<tr><td>{html.escape(label)}</td><td>{value:+.2f} {unit}</td>'
                   f'<td>[{l:+.2f}, {u:+.2f}]</td><td>{num}</td></tr>'
                   for label, value, l, u, unit, num, _ in sensitivities)
    years_network = '、'.join(f'{year} 年起 {len(ids)} 个' for year, ids in sorted(cohorts.items()))
    source_links = [
        ('联合国 Comtrade API 文档', 'https://comtradeplus.un.org/en/api-docs'),
        ('联合国 Comtrade 商品编码与贸易地域参考', 'https://comtrade.un.org/en/reference-tables'),
        ('WCO HS 2007/2012 对照表', 'https://www.wcoomd.org/pt-pt/topics/nomenclature/instrument-and-tools/hs_nomenclature_previous_editions/correlations-tables_2012.aspx'),
        ('WCO HS 2012/2017 表 I', 'https://www.wcoomd.org/-/media/wco/public/global/pdf/topics/nomenclature/instruments-and-tools/hs-nomenclature-2017/2016/table_i_trp1712_en_rev1.pdf?db=web'),
        ('人民银行 2018 年人民币国际化报告（表 3）', 'https://www.pbc.gov.cn/en/3688241/3688636/3828468/3828482/2025080817511239646/2019051614562045273.pdf'),
        ('人民银行 2020 年人民币国际化报告（英文原文）', 'https://www.caixinglobal.com/upload/PBOC-2020-RMB-International-Report.pdf'),
        ('中韩自贸协定', 'https://fta.mofcom.gov.cn/article/e/enkorea/enkoreanews/202601/57878.html'),
        ('中瑞自贸协定', 'https://www.seco.admin.ch/en/free-trade-agreement-china'),
        ('多期 DID 方法', 'https://doi.org/10.1016/j.jeconom.2020.12.001'),
    ]
    links = ''.join(f'<li><a href="{html.escape(url, quote=True)}">{html.escape(label)}</a></li>'
                    for label, url in source_links)
    page = f'''<!doctype html>
<html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>人民币清算行与中国商品进入｜实证预研</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#f1f2ef;color:#222b34;font-family:"Microsoft YaHei","PingFang SC",sans-serif;line-height:1.72}}
main{{max-width:1000px;padding:46px 32px;margin:auto}}header{{border-bottom:3px solid #303d59;padding:0 0 20px;margin-bottom:26px}}
h1{{font-size:clamp(26px,5vw,42px);line-height:1.2;margin:0 0 12px}}h2{{font-size:22px;line-height:1.4;margin:26px 0 12px}}
p{{margin:8px 0 13px}}.lede{{font-size:18px}}.muted{{color:#535f6a;font-size:14px}}
.metrics{{display:grid;grid-template-columns:repeat(auto-fit,minmax(175px,1fr));gap:12px;margin:18px 0 28px}}
.metric{{padding:14px 16px;background:#fff;border:1px solid #dfe4e8}}.metric strong{{display:block;font-size:26px;color:#263f63}}
section{{margin-bottom:26px}}.chart{{background:#fff;border:1px solid #dfe4e8;padding:9px 13px}}
.chart svg{{display:block;width:100%;height:auto}}svg text{{fill:#485360;font-size:15px}}.grid{{stroke:#e4e8ea}}.zero{{stroke:#344863;stroke-width:1.5}}.authorization{{stroke:#a4aab2;stroke-dasharray:4 5}}
.table-wrap{{overflow:auto}}table{{width:100%;border-collapse:collapse;background:#fff;font-variant-numeric:tabular-nums}}
th,td{{padding:8px 12px;text-align:right;border-bottom:1px solid #e1e6ea;white-space:nowrap}}
th:first-child,td:first-child{{text-align:left}}th{{background:#334661;color:#fff}}a{{color:#2f527b}}
@media print{{body{{background:#fff}}main{{padding:0 16px}}section{{break-inside:avoid}}}}
</style>
<main><header><h1>人民币清算行与中国商品进入</h1><p>2008—2019 年真实贸易数据实证预研 · 2026 年 11 月 23 日</p></header>
<p class="lede"><strong>数据和多期 DID 已跑通。</strong> 第 85 章样本中，清算行授权后新增出口品种的估计效应很小，区间跨零；缩短无出口窗口时点估计翻为负值。当前证据不足以确定政策是否提高商品进入，建议将本项目保留为候选，待全品类样本复验后决定定题。</p>
<div class="metrics"><div class="metric"><strong>{len(raw):,}</strong>实际取得的商品出口记录</div>
<div class="metric"><strong>{complete_n} / {n}</strong>贸易目的地 / 进入主估计</div>
<div class="metric"><strong>{effect:+.2f} 种</strong>政策后前四个完整年度的平均估计</div>
<div class="metric"><strong>[{lo:+.2f}, {hi:+.2f}]</strong>基准的 95% 区间（种）</div></div>
<section><h2>政策前后动态</h2><div class="chart">{''.join(chart)}</div>
<p class="muted">纵轴为每个目的地当年新增的六位商品种数，系数为相对授权前最后一个完整年份（第 −2 年）的双重差分。授权当年（第 −1 年）留空。竖线为按目的地重抽样得到的 95% 逐点区间。第 −4、−3 年的政策前系数联合检验 p = {pre:.3f}。小样本下检验辨别力有限。</p></section>
<section><h2>换一种口径，结果有多大变化</h2><div class="table-wrap"><table><thead><tr><th>规格</th><th>平均估计</th><th>95% 区间</th><th>目的地数</th></tr></thead><tbody>{rows}</tbody></table></div>
<p>逐一剔除单个目的地后，基准点估计介于 {min_out[1]:+.2f} 种（剔除{html.escape(min_out[0])}）和 {max_out[1]:+.2f} 种（剔除{html.escape(max_out[0])}）之间。同期两个自贸协定通过剔除韩国、瑞士另查。货币互换、其他协定和共同冲击仍需在正式样本中核对。</p></section>
<section><h2>样本与估计方法</h2>
<ol><li><strong>贸易记录。</strong> 中国为报告方，18 个贸易目的地，UN Comtrade 第 85 章全部六位商品。共 {len(manifest)} 个有数据的市场年度。每个保留查询均低于 API 的 500 条上限。达到上限的组合已拆开重取。</li>
<li><strong>商品可比性。</strong> 2008—2011 年为 HS 2007，2012—2016 年为 HS 2012，2017—2019 年为 HS 2017。基准保留三个版本均存在并且未在 WCO 对照表明确标成变动的 {product_n} 种编码。更严格的口径剔除了对照表提到的可能受范围调整的相关四位税目。</li>
<li><strong>因变量。</strong> 前三年在相同市场均未观察到正出口、当年有正出口的商品种数。首次观测可能包含中断后重新出口。金额门槛在当年和三个历史年份统一适用。按在险商品标准化的规格仅作敏感性比较，其分母也可能受早期政策影响。</li>
<li><strong>处理时点。</strong> 用首家清算行授权后的次年作为首个完整处理年。主估计用两批处理组（{years_network}，共 {treated_n} 个）和截至 2019 年末尚未授权的 {control_n} 个目的地。新加坡 2013 年已授权，贸易数据保留在面板，但其单独批次未进入主估计。</li>
<li><strong>估计量。</strong> 逐批计算处理组自基准年的平均变化与未设立对照组同期变化之差，按处理组规模汇总；再对第 0 到第 3 年等权平均。区间对处理批次和对照组分别按目的地进行 {BOOTSTRAPS:,} 次有放回抽样。共同对照组在各批次复用同一抽样。这个小样本估计没有纳入额外贸易政策协变量。</li></ol>
<p class="muted">贸易地域 757 为瑞士含列支敦士登，政策时点来自瑞士；579 为挪威含斯瓦尔巴和扬马延。尚未跑过完整全球全商品 BACI 面板。</p></section>
<section><h2>复核</h2><p>附有回归结果、分批次结果、逐一剔除结果、市场年度面板、编码筛查、原始查询链接和逐商品贸易明细。解压后在安装 NumPy 的 Python 环境运行 <code>python run_empirical.py</code> 可重算全部表和图区间。</p><ul>{links}</ul></section>
</main></html>'''
    tables['先打开_实证预研报告.html'] = page.encode('utf-8')
    tables['run_empirical.py'] = Path(__file__).read_bytes()
    out = ROOT / '人民币清算行_实证可行性测试.zip'
    with ZipFile(out, 'w', compression=ZIP_DEFLATED, compresslevel=8) as bundle:
        for name, body in tables.items():
            bundle.writestr(name, body)
    with ZipFile(out) as bundle:
        assert bundle.testzip() is None
        assert all(bundle.read(name) == body for name, body in tables.items())
    print('FILE', out)


if __name__ == '__main__':
    main()
