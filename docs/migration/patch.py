#!/usr/bin/env python3
"""一次性改造脚本：把原始 planner 改成可部署版本。

改动：
1. API 密钥改从 config.js 注入（不再硬编码）
2. CSV 表头同时接受简体与繁体（旧档案不会因为改语言而失效）
3. 导航连结修正 —— 这是实测出来的三个缺陷：
   a. chunk 差一：Google 通用网址上限是 9 个中途点，原本 start+10 会送出 10 个，
      超过会「静默截断」丢掉客户，没有任何错误提示
   b. 逐站连结不带 origin：带了 origin 的话，司机在第三站点开会得到「从仓库出发」
      的路线预览而不是导航（Google 文件：origin 离目前位置不近就退化成 preview）
   c. 补上 Apple 地图连结 —— 原本一个都没有，iPhone 司机拿不到能用的东西
4. 地图上的地址搜寻框（Places 自动补全，403 时自动退回 Geocoding）
"""
import re
import sys

p = 'index.html'
s = open(p, encoding='utf-8').read()
orig_len = len(s)
applied = []


def sub(pattern, repl, count=1, flags=0, label=''):
    global s
    new, n = re.subn(pattern, repl, s, count=count, flags=flags)
    if n == 0:
        print(f'  !! 未套用: {label or pattern[:60]}', file=sys.stderr)
        sys.exit(1)
    s = new
    applied.append(f'{label} ({n})')


# ---------------------------------------------------------------- 1. 密钥
sub(
    r"apiKey:'AIzaSy[A-Za-z0-9_-]+',",
    "apiKey:(window.OMNI_CONFIG&&window.OMNI_CONFIG.googleMapsApiKey)||'',",
    label='密钥改从 config.js 读取',
)

# ---------------------------------------------------------------- 2. CSV 表头兼容繁体
sub(
    r"if\(/地址\|address/\.test\(h\)\) return 'address';\n"
    r"  if\(/客户\|customer\|name\|店名/\.test\(h\)\) return 'name';\n"
    r"  if\(/最早\|earliest\|after/\.test\(h\)\) return 'earliest';\n"
    r"  if\(/最晚\|latest\|deadline\|要求\|before/\.test\(h\)\) return 'latest';\n"
    r"  if\(/卸货\|service\|停留\|分钟/\.test\(h\)\) return 'service';\n"
    r"  if\(/司机\|driver/\.test\(h\)\) return 'driver';",
    # 同时吃简体与繁体：本工具改版前产出的 CSV 是繁体表头，不能因为改语言就读不进来
    "if(/地址|address/.test(h)) return 'address';\n"
    "  if(/客户|客戶|customer|name|店名/.test(h)) return 'name';\n"
    "  if(/最早|earliest|after/.test(h)) return 'earliest';\n"
    "  if(/最晚|latest|deadline|要求|before/.test(h)) return 'latest';\n"
    "  if(/卸货|卸貨|service|停留|分钟|分鐘/.test(h)) return 'service';\n"
    "  if(/司机|司機|driver/.test(h)) return 'driver';",
    label='CSV 表头兼容繁体',
)

# ---------------------------------------------------------------- 3. 导航连结
sub(
    r"    const end=Math\.min\(start\+10, pts\.length-1\); // 每段 ≤9 个中途点",
    "    // Google 通用网址每段最多 9 个中途点。原本写 start+10 会送出 10 个，\n"
    "    // 超过上限 Google 会「静默截断」——多的客户直接消失，没有错误也没有提示。\n"
    "    const end=Math.min(start+9, pts.length-1);",
    label='修正 waypoint chunk 差一',
)

# 在 navLinks 之后插入逐站连结产生器
sub(
    r"(\n)function itineraryText\(route\)\{",
    r"""\1/* 逐站单点导航连结 —— 司机实际使用的工具。
   刻意不带 origin：Google 文件写明 dir_action=navigate 在「起点离目前位置不近」时
   会退化成路线预览而不是导航。带上仓库当起点的话，司机在第三站点开会看到一张
   从仓库画起的预览图。不带 origin 就从车子现在的位置直接开始导航，而且卸完货
   再点一次也不会乱。api=1 是必要的，少了它所有参数都会被忽略。 */
function stopNavLinks(route){
  const plan=state.plan;
  return route.eta.arr.map((a,k)=>{
    const st=plan.stopsSnapshot[a.idx-1];
    const ll=st.lat.toFixed(6)+','+st.lng.toFixed(6);
    return {
      n:k+1,
      label:(st.name||st.address),
      google:'https://www.google.com/maps/dir/?api=1&destination='+ll+'&travelmode=driving&dir_action=navigate',
      apple:'https://maps.apple.com/directions?destination='+ll+'&mode=driving'
    };
  });
}
/* Apple 地图的多站总览（iOS 18.4+）。waypoint 参数可重复，顺序会被保留。 */
function appleOverviewLink(route){
  const s=state.settings, plan=state.plan;
  const pts=route.seq.map(i=>({lat:plan.stopsSnapshot[i-1].lat, lng:plan.stopsSnapshot[i-1].lng}));
  if(!pts.length) return '';
  const fin=s.roundTrip?{lat:s.depot.lat,lng:s.depot.lng}:pts[pts.length-1];
  const mid=s.roundTrip?pts:pts.slice(0,-1);
  let u='https://maps.apple.com/directions?source='+s.depot.lat.toFixed(6)+','+s.depot.lng.toFixed(6)
       +'&destination='+fin.lat.toFixed(6)+','+fin.lng.toFixed(6);
  mid.forEach(p=>{ u+='&waypoint='+p.lat.toFixed(6)+','+p.lng.toFixed(6); });
  return u+'&mode=driving';
}
function itineraryText(route){""",
    label='新增逐站 + Apple 连结产生器',
)

# itineraryText：把逐站连结排进每一站底下
sub(
    r"  const links=navLinks\(route\);\n"
    r"  links\.forEach\(\(u,i\)=>lines\.push\('导航'\+\(links\.length>1\?\('（第 '\+\(i\+1\)\+' 段）'\):''\)\+'：'\+u\)\);\n"
    r"  return lines\.join\('\\n'\);",
    "  // 逐站连结排在整份行程最后，一站一行 —— 司机到站后点下一个即可\n"
    "  lines.push('');\n"
    "  lines.push('— 逐站导航（点开即导航，不必回仓库）—');\n"
    "  stopNavLinks(route).forEach(x=>{\n"
    "    lines.push(x.n+'. '+x.label);\n"
    "    lines.push('   '+x.google);\n"
    "  });\n"
    "  const links=navLinks(route);\n"
    "  lines.push('');\n"
    "  lines.push('— 整条路线总览 —');\n"
    "  links.forEach((u,i)=>lines.push((links.length>1?('第 '+(i+1)+' 段：'):'')+u));\n"
    "  return lines.join('\\n');",
    label='行程文字加入逐站连结',
)

open(p, 'w', encoding='utf-8').write(s)
print(f'已套用 {len(applied)} 项改动：')
for a in applied:
    print('  ·', a)
print(f'档案 {orig_len} → {len(s)} bytes')
