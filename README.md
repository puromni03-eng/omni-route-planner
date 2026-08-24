# Omni 派车路线规划

Omni Ingredients 内部工具。输入一批送货地址，自动分给多个司机、排出最省时的顺序，
并考虑**指定到达时间**和**即时路况**，产出可以直接发给司机的行程与导航连结。

**线上版**：https://puromni03-eng.github.io/omni-route-planner/

---

## 它做什么

- **地址输入**：整批粘贴、逐笔输入、CSV／Excel 导入，或直接在地图上搜索
- **时间窗**：每一站可以指定「几点前要到」「几点后才收货」或一个区间
- **多司机**：1–8 个司机自动分派，也可以把某一站钉死给指定司机
- **即时路况**：用 Google Routes API 验算，ETA 是带路况的，不是直线距离估的
- **导航连结**：产出司机手机上点开就能用的连结，Google 地图和 Apple 地图都有
- **资料只在本机**：站点、设定、定位快取全部存在你自己浏览器的 localStorage，
  不上传任何伺服器（Google API 呼叫除外）

---

## 本地开发

```bash
cp .env.example .env      # 填入 GOOGLE_MAPS_API_KEY
npm run config            # 产生 config.js
npm run serve             # 起一个本地伺服器
```

不要用 `file://` 直接打开 —— Places 搜索的 `fetch` 会因为 origin 是 `null` 而失败。

## 部署

推到 `main` 就会自动部署到 GitHub Pages。密钥从 repo 的
**Settings → Secrets and variables → Actions** 里的 `GOOGLE_MAPS_API_KEY` 注入。

---

## ⚠️ 关于 API 密钥，必须讲清楚的一件事

**Maps JavaScript API 的密钥必然会出现在浏览器里，没有任何办法隐藏它。**
`.env` 和 GitHub Secret 能做到的是「不进 git 历史」，**不是**「使用者看不到」。

真正保护密钥的是 **HTTP referrer 限制**：

> Google Cloud Console → APIs & Services → Credentials → 点选密钥
> → Application restrictions → **HTTP referrers**
> → 加入 `https://puromni03-eng.github.io/*`

没设这个的话，任何人打开页面、按 F12 就能拿走密钥去用你的额度。

### 密钥需要放行的 API

在同一个页面的 **API restrictions** 清单里，这些都要在：

| API | 用途 | 少了会怎样 |
|---|---|---|
| Maps JavaScript API | 地图本体 | 整张地图不显示 |
| Geocoding API | 地址转座标 | 站点无法定位 |
| **Routes API** | 路况、路线、ETA | 无法规划路线 |
| Places API (New) | 搜索框自动补全 | **自动降级**成按 Enter 搜索，不会报错 |

注意是 **Routes API**，不是 legacy 的 Directions API —— 后者 Google 已不开放给新专案。

---

## 给司机的连结：为什么是「一站一个」

行程文字里每一站底下都有自己的导航连结，而不是一个多站连结。这是刻意的：

1. **多站连结在中途点开会「重新从仓库出发」**。Google 文件写明 `dir_action=navigate`
   在起点离目前位置不近时会退化成路线预览。司机在第三站点开，看到的是一张从仓库
   画起的图，不是导航。逐站连结不带起点，直接从车子现在的位置开始导航。
2. **司机每站要停 10–40 分钟**。卸完货再点一次，逐站连结的行为是一致的。
3. **多站连结有静默截断的风险**。Google 通用网址的中途点上限，在手机浏览器是 3 个、
   有装 App 才 9 个。超过不会报错，**多出来的客户直接从路线上消失**。

整条路线的总览连结仍然会附在最后，那是给派车员看的，不是给司机用的。

---

## 已知限制

- 单日行程，不支援跨午夜的时间窗
- 规划未来时段用的是 Google 的**预测**路况；当天早上重跑一次会更准
- 没有司机端回报（送达打勾、拍照存证），需要司机用简讯回覆
- 资料存在浏览器，换一台电脑就没有 —— 两个派车员不共用状态

---

## 相关

- 司机即时定位：[Traccar](https://track.omniingredients.com)（`IT/traccar/`）
- 工作区来源：`IT/omni-route-planner/`
