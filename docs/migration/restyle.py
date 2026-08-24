# -*- coding: utf-8 -*-
"""视觉调整：移除页脚、把版面做干净。

方向是「少即是多」：靠留白与阴影分层，而不是每块都套一圈硬边框。
"""
import io
import re
import sys

P = 'index.html'
s = io.open(P, encoding='utf-8').read()
n0 = len(s)
done = []


def rep(old, new, label):
    global s
    if old not in s:
        sys.exit('!! 未找到：' + label)
    s = s.replace(old, new, 1)
    done.append(label)


# ---------------------------------------------------------------- 移除页脚
rep('<footer>Omni Ingredients 内部工具・路况与路线由 Google Maps 平台提供・本页所有数据只存在你的浏览器</footer>\n',
    '', '移除页脚')
rep('footer{padding:8px 18px 20px;color:var(--muted);font-size:12px}\n', '', '移除页脚样式')
s = s.replace(',footer,', ',')
s = s.replace('#settingsPanel,#inputCard', '#settingsModal')
done.append('清掉失效选择器')

# 页脚没了，地图可以吃满
rep('height:calc(100vh - 90px)', 'height:calc(100vh - 76px)', '地图补满页脚空位')

# ---------------------------------------------------------------- 调性
rep('  --brand:#1a5bb8; --brand-ink:#ffffff; --ok:#188038; --warn:#b45309; --bad:#d93025;',
    '  --brand:#1a5bb8; --brand-ink:#ffffff; --ok:#188038; --warn:#b45309; --bad:#d93025;\n'
    '  --shadow:0 1px 2px rgba(15,37,71,.05), 0 6px 20px -10px rgba(15,37,71,.16);\n'
    '  --shadow-lg:0 1px 4px rgba(15,37,71,.16), 0 12px 32px -10px rgba(15,37,71,.34);',
    '新增阴影变量')

rep('header{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:10px 18px;background:#12305e;color:#fff;position:sticky;top:0;z-index:50}',
    'header{display:flex;align-items:center;justify-content:space-between;gap:16px;padding:11px 20px;'
    'background:linear-gradient(180deg,#17417c,#102c57);color:#fff;position:sticky;top:0;z-index:50;'
    'box-shadow:0 1px 0 rgba(255,255,255,.07),0 6px 18px -10px rgba(15,37,71,.6)}',
    'header 质感')

rep('.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 16px}',
    '.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:16px 18px;'
    'box-shadow:var(--shadow)}',
    '卡片阴影与圆角')

rep('.card h2{font-size:15px;margin:0 0 10px;display:flex;align-items:center;gap:6px}',
    '.card h2{font-size:13.5px;margin:0 0 10px;display:flex;align-items:center;gap:6px;'
    'letter-spacing:.02em;color:var(--muted);font-weight:600;text-transform:none}',
    '卡片标题收敛成小标')

rep('#map{width:100%;height:calc(100vh - 76px);min-height:420px;border-radius:12px;border:1px solid var(--line);background:#e8edf3}',
    '#map{width:100%;height:calc(100vh - 76px);min-height:420px;border-radius:14px;'
    'border:1px solid var(--line);background:#e8edf3;box-shadow:var(--shadow)}',
    '地图对齐卡片视觉')

rep('button.primary{background:var(--brand);border-color:var(--brand);color:#fff;font-weight:700}',
    'button.primary{background:var(--brand);border-color:var(--brand);color:#fff;font-weight:600;'
    'box-shadow:0 1px 2px rgba(26,91,184,.28),0 5px 16px -6px rgba(26,91,184,.5)}\n'
    'button.primary:hover{filter:brightness(1.07)}',
    '主按钮质感')

# 搜索框：更接近 Google Maps 的手感
rep('#mapSearchBox{display:flex;align-items:center;gap:8px;background:#fff;border-radius:24px;\n'
    '  box-shadow:0 2px 8px rgba(0,0,0,.18);padding:0 8px 0 16px;height:44px}',
    '#mapSearchBox{display:flex;align-items:center;gap:10px;background:#fff;border-radius:26px;\n'
    '  box-shadow:var(--shadow-lg);padding:0 8px 0 18px;height:48px;transition:box-shadow .15s}\n'
    '#mapSearchBox:focus-within{box-shadow:0 1px 4px rgba(15,37,71,.2),0 14px 36px -10px rgba(15,37,71,.45)}',
    '搜索框质感')

rep('#mapSearch{flex:1;border:0;outline:0;font-size:14px;height:42px;background:transparent;color:var(--ink)}',
    '#mapSearch{flex:1;border:0;outline:0;font-size:14.5px;height:46px;background:transparent;color:var(--ink)}',
    '搜索框字级')

rep('#mapSuggest{background:#fff;border-radius:12px;box-shadow:0 2px 10px rgba(0,0,0,.2);\n'
    '  margin-top:6px;overflow:hidden;display:none;max-height:300px;overflow-y:auto}',
    '#mapSuggest{background:#fff;border-radius:14px;box-shadow:var(--shadow-lg);\n'
    '  margin-top:8px;overflow:hidden;display:none;max-height:320px;overflow-y:auto}',
    '建议清单质感')

io.open(P, 'w', encoding='utf-8').write(s)
print('已套用 %d 项：' % len(done))
for d in done:
    print('  ·', d)
print('  %d → %d bytes' % (n0, len(s)))
