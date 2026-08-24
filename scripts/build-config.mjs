#!/usr/bin/env node
/**
 * 产生 config.js —— 本地开发和 CI 走同一条路径，不会出现「本地能跑、线上不能跑」。
 *
 * 密钥来源，依序：
 *   1. 环境变量 GOOGLE_MAPS_API_KEY   （GitHub Actions 从 Secret 注入用这条）
 *   2. 专案根目录的 .env              （本地开发用这条，已 gitignore）
 *
 * ⚠️ 要讲清楚的一件事：Maps JavaScript API 的密钥**必然**会出现在浏览器里，
 * 这是它的运作方式，没有任何办法隐藏。config.js 能做到的只是「不进 git 历史」。
 * 真正保护密钥的是 Google Console 里的 **HTTP referrer 限制** —— 把密钥锁死在
 * 你的网域上，别人抄走也用不了。部署后请务必去设定。
 */
import { readFileSync, writeFileSync, existsSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { dirname, join } from 'node:path'

const root = join(dirname(fileURLToPath(import.meta.url)), '..')

function fromEnvFile() {
  const f = join(root, '.env')
  if (!existsSync(f)) return null
  for (const line of readFileSync(f, 'utf8').split('\n')) {
    const t = line.trim()
    if (!t || t.startsWith('#')) continue
    const i = t.indexOf('=')
    if (i < 0) continue
    if (t.slice(0, i).trim() === 'GOOGLE_MAPS_API_KEY') {
      return t.slice(i + 1).trim().replace(/^["']|["']$/g, '')
    }
  }
  return null
}

const key = process.env.GOOGLE_MAPS_API_KEY || fromEnvFile() || ''

if (!key) {
  console.error('\n✗ 找不到 GOOGLE_MAPS_API_KEY。')
  console.error('  本地：把 .env.example 复制成 .env 并填入密钥')
  console.error('  CI  ：在 repo 的 Settings → Secrets → Actions 新增 GOOGLE_MAPS_API_KEY\n')
  process.exit(1)
}

writeFileSync(
  join(root, 'config.js'),
  `// 建置产生 —— 请勿手改，也不要提交进 git。\n` +
  `window.OMNI_CONFIG = { googleMapsApiKey: ${JSON.stringify(key)} };\n`
)

// 只印头尾，避免密钥落进 CI 日志
console.log(`✓ config.js 已产生（密钥 ${key.slice(0, 6)}…${key.slice(-4)}，长度 ${key.length}）`)
