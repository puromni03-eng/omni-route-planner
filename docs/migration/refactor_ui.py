# -*- coding: utf-8 -*-
"""UI 重构：地址只从地图搜索框输入、设置收进弹窗、车辆与日期上 header。

设计原则：**所有 input 的 id 一律不变，只搬位置。**
renderSettings() / readSettingsFromUI() 靠 id 找元素，元素在 header 还是在弹窗里
对它们没差别 —— 改 id 才是会引爆一连串修补的做法。
"""
import io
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


def cut(a, b, label, keep_b=False):
    """删掉 a 起、b 迄的整段；keep_b=True 则保留 b 本身。"""
    global s
    i = s.find(a)
    if i < 0:
        sys.exit('!! 未找到起点：' + label)
    j = s.find(b, i)
    if j < 0:
        sys.exit('!! 未找到终点：' + label)
    s = s[:i] + (b if keep_b else '') + s[j + len(b):]
    done.append(label)


# ---------------------------------------------------------------- CSS
rep('.hdr-btns{display:flex;gap:8px}',
    """.hdr-btns{display:flex;gap:8px}
/* header 上摆的是「每天都要动」的三样：车辆、日期、出发时间。
   其余设定（密钥、仓库、卸货默认值）收进弹窗，平常不该占版面。 */
.hdr-live{display:flex;align-items:center;gap:14px;flex-wrap:wrap}
.hdr-live .fld{display:flex;align-items:center;gap:6px;font-size:12.5px;opacity:.92}
.hdr-live input{background:rgba(255,255,255,.13);border:1px solid rgba(255,255,255,.28);
  color:#fff;border-radius:6px;padding:5px 7px;font-size:13px}
.hdr-live input:focus{outline:2px solid rgba(255,255,255,.5);outline-offset:-1px}
.hdr-live input[type=number]{width:50px}
.hdr-live input[type=date]{width:142px}
.hdr-live input[type=time]{width:98px}
.hdr-live input::-webkit-calendar-picker-indicator{filter:invert(1);opacity:.75}
#driverNames{display:flex;gap:6px;align-items:center}
#driverNames input{width:74px}
#driverNames .dot{width:9px;height:9px;border-radius:50%;display:inline-block;flex:0 0 auto;margin-right:-2px}
@media (max-width:980px){ header{flex-wrap:wrap} .hdr-live{width:100%;order:3;padding-top:4px} }""",
    'header 控件 CSS')

# ---------------------------------------------------------------- header
rep("""<header>
  <div>
    <h1>🚚 Omni 派车路线规划</h1>
    <div class="sub">多司机・即时路况・指定到达时间</div>
  </div>
  <div class="hdr-btns">
    <button class="ghost" id="btnSettings">⚙️ 设置</button>
  </div>
</header>""",
    """<header>
  <h1>🚚 Omni 派车路线app</h1>
  <div class="hdr-live">
    <span class="fld">车辆 <input type="number" id="numDrivers" min="1" max="8" value="2"></span>
    <span id="driverNames"></span>
    <span class="fld">日期 <input type="date" id="departDate"></span>
    <span class="fld">出发 <input type="time" id="departTime"></span>
  </div>
  <div class="hdr-btns">
    <button class="ghost" id="btnSettings" title="设置">⚙️</button>
  </div>
</header>""",
    'header 改版')

# ---------------------------------------------------------------- 设置弹窗
rep('<div id="alerts"></div>',
    """<div id="alerts"></div>

<div class="modal" id="settingsModal">
  <div class="box" style="max-width:560px">
    <button class="close" id="btnCloseSettings">✕</button>
    <h2>⚙️ 设置</h2>
    <div class="grid">
      <label class="f full"><b>出发仓库（起点＝终点）</b>
        <div class="row">
          <input type="text" id="depotAddress" placeholder="例：2121 Maple Privado, Ontario, CA 91761">
          <button class="small" id="btnDepotGeo">定位</button>
        </div>
      </label>
      <div class="full" id="depotStatus"></div>
      <label class="f"><b>缺省卸货时间（分钟／站）</b>
        <input type="number" id="defaultService" min="0" value="10"></label>
      <label class="f full"><input type="checkbox" id="chkRoundTrip" checked> 送完回仓（来回路线）</label>
      <label class="f full"><b>Google Maps API 密钥</b>
        <div class="row">
          <input type="password" id="apiKey" autocomplete="off" placeholder="部署时自动注入，一般不必动">
          <button class="small" id="btnShowKey">显示</button>
        </div>
        <span class="hint">正常由部署流程注入；这里留着只为临时覆写。</span>
      </label>
    </div>
    <div class="row" style="margin-top:14px">
      <button class="primary" id="btnSaveSettings">保存设置</button>
      <span class="hint">设置与定位结果只保存在这台电脑的浏览器里。</span>
    </div>
  </div>
</div>""",
    '新增设置弹窗')

# ---------------------------------------------------------------- 移除左侧两张卡
cut('  <section class="card" id="settingsPanel">',
    '  <section class="card" id="inputCard">',
    '移除左侧设置面板', keep_b=True)

cut('  <section class="card" id="inputCard">',
    '    <div id="stopsWrap"></div>\n  </section>',
    '移除地址输入卡（粘贴／逐笔／CSV）')

rep('  <div id="planBar" class="card" style="display:flex">',
    """  <section class="card">
    <h2>📍 送货站点</h2>
    <div class="hint" style="margin:-4px 0 8px">在右边地图的搜索框输入地址加入；客户名称、时间要求、卸货分钟可直接在下表修改。</div>
    <div id="stopsWrap"></div>
  </section>

  <div id="planBar" class="card" style="display:flex">""",
    '重建站点清单卡片')

# ---------------------------------------------------------------- 移除已删元素的 JS
cut('/* 粘贴清单 */', '/* 导入文件 */', '移除粘贴清单与逐笔输入处理')
cut("$('btnTemplate').onclick=()=>{", "function headerMap(h){", '移除 CSV 范本下载', keep_b=True)
cut("$('fileInput').addEventListener('change', async e=>{", "\n});\n", '移除档案汇入处理')
cut("/* 分页 */\ndocument.querySelectorAll('.tabs button').forEach(b=>{",
    "$('btnPlan').onclick=doPlan;", '移除分页切换', keep_b=True)

# ---------------------------------------------------------------- 弹窗开关 + header 即时保存
rep("$('btnSettings').onclick=()=>{ $('settingsPanel').scrollIntoView({behavior:'smooth'}); };",
    """$('btnSettings').onclick=()=>{ renderSettings(); $('settingsModal').classList.add('open'); };
$('btnCloseSettings').onclick=()=>$('settingsModal').classList.remove('open');
$('settingsModal').addEventListener('click',e=>{
  if(e.target===$('settingsModal')) $('settingsModal').classList.remove('open');
});
/* header 上的车辆／日期／出发时间没有「保存」按钮可按 —— 改完就存。
   否则改了日期却没生效，是那种完全没有征兆的错。 */
['numDrivers','departDate','departTime'].forEach(id=>{
  $(id).addEventListener('change',()=>{ readSettingsFromUI(); renderDriverInputs(); });
});""",
    '弹窗开关 + header 即时保存')

s = s.replace("s.driverNames.push('司机 '+(s.driverNames.length+1))",
              "s.driverNames.push('车 '+(s.driverNames.length+1))")
done.append('新增车辆的后备名称')

io.open(P, 'w', encoding='utf-8').write(s)
print('已套用 %d 项：' % len(done))
for d in done:
    print('  ·', d)
print('  %d → %d bytes' % (n0, len(s)))
