# Settrade Agent Kit

[English](README.md) | **ไทย**

[![CI](https://github.com/BlackOceanX/settrade-agent-kit/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/BlackOceanX/settrade-agent-kit/actions/workflows/ci.yml)
[![Latest release](https://img.shields.io/github/v/release/BlackOceanX/settrade-agent-kit?include_prereleases)](https://github.com/BlackOceanX/settrade-agent-kit/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

MCP Server, CLI และ Agent Skills สำหรับ Settrade Open API โดยใช้ Python 3.11+ และ SDK ทางการ settrade-v2

อ่าน [AI Use Policy](AI_USE_POLICY.md) ก่อนเปิดให้ agent เรียก tools ที่ส่งคำสั่งซื้อขาย โปรเจกต์เผยแพร่ภายใต้ [MIT License](LICENSE)

โปรเจกต์นี้ออกแบบให้รันเป็น process ในเครื่องผ่าน stdio เป็นหลัก มี profile ให้เลือกเพียง demo และ live ค่า App ID, App Secret และ PIN อ่านจากไฟล์ local แล้วใช้ภายใน process เท่านั้น ไม่มี Authorization Header ที่ client ต้องส่ง และไม่มี tool argument สำหรับ credentials

## ความสามารถ

- MCP stdio server แบ่ง tools เป็น market, analytics, equity, derivatives, account และ system
- ตั้งค่า demo/live แยกกันใน ~/.settrade/config.toml
- ใช้ Settrade Investor session ซ้ำระหว่าง tool calls และ re-login พร้อม retry หนึ่งครั้งเมื่อ session หมดอายุ
- คืน structured error สำหรับข้อผิดพลาดจาก SDK, HTTP และ network
- เริ่มแบบ read-only ทั้ง demo และ live; ระบุ --enable-trading จึงจะเปิดเครื่องมือส่ง/ยกเลิกคำสั่ง
- จำกัดคำขอใน process ไว้ต่ำกว่า default quota ของ SDK และเปิด SDK auto queue
- ปิด SDK file logger เพื่อไม่เก็บ raw broker error ลงไฟล์
- มี CLI สำหรับสร้างและตรวจ local config
- มี skills แยกตามกลุ่ม tools
- อ่าน market status แบบ realtime ผ่าน Exchange Info MQTT และคำนวณ technical indicators จาก candles
- เก็บ JSON fractional values ของ SDK เป็น `Decimal` ภายใน process และส่งค่าคำนวณเป็น decimal strings เพื่อคง precision

## ความต้องการ

- Python 3.11 ขึ้นไป
- Settrade Open API credentials จากโบรกเกอร์
- Settrade SDK v2 รองรับข้อมูล market, equity และ derivatives ตามสิทธิ์ของ broker

ดูเอกสารจาก [Settrade Open API](https://developer.settrade.com/open-api) และ [Settrade SDK v2 บน PyPI](https://pypi.org/project/settrade-v2/).

## ติดตั้ง

ตัวอย่างสำหรับ Windows PowerShell:

~~~powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e .
settrade config init
~~~

แก้ไฟล์ ~/.settrade/config.toml และกรอก credentials ของ profile ที่ใช้ จากนั้นตรวจ config โดยไม่แสดงค่า secret:

~~~powershell
settrade config validate --profile demo
settrade config validate --profile live
~~~

คำสั่ง init ไม่เขียนทับไฟล์เดิม หากต้องการสร้าง template ใหม่ให้ใช้:

~~~powershell
settrade config init --force
~~~

ไฟล์ config มีข้อมูลที่ใช้เข้าถึงบัญชีจริง จึงต้องเก็บไว้บนเครื่องที่เชื่อถือได้ ห้าม commit หรือส่งไฟล์นี้ให้ AI

## ตัวอย่าง config

คำสั่ง settrade config init จะสร้าง template สอง profile:

~~~toml
[profiles.demo]
app_id = "YOUR_DEMO_APP_ID"
app_secret = "YOUR_DEMO_APP_SECRET"
app_code = "SANDBOX"
broker_id = "SANDBOX"
equity_account_no = ""
derivatives_account_no = ""
pin = ""

[profiles.live]
app_id = "YOUR_LIVE_APP_ID"
app_secret = "YOUR_LIVE_APP_SECRET"
app_code = "YOUR_BROKER_APP_CODE"
broker_id = "000"
equity_account_no = ""
derivatives_account_no = ""
pin = ""
~~~

ใน demo ให้ใช้ credentials สำหรับ Sandbox และ broker_id เป็น SANDBOX หรือ 098 ส่วน live ต้องใช้ broker_id ตัวเลข 3 หลักที่โบรกเกอร์กำหนด ระบุ account number เฉพาะตลาดที่เปิดใช้ PIN เก็บในเครื่องเพื่อให้ MCP ส่งคำสั่งได้โดยไม่ส่ง PIN กลับไปที่ client

## Quick Start: Grok Bot และ Grok Build ผ่าน stdio

ติดตั้งแพ็กเกจและ config ใน runtime เดียวกับที่เปิด stdio process ตัวอย่าง TOML นี้ใช้กับ Grok Build Terminal UI (`~/.grok/config.toml`) และ MCP host ที่ใช้ schema เดียวกัน:

~~~toml
[mcp_servers.settrade]
command = "C:/path/to/settrade-agent-kit/.venv/Scripts/settrade-mcp.exe"
args = ["--profile", "demo", "--modules", "all", "--read-only"]
startup_timeout_sec = 30
~~~

ถ้าติดตั้ง command ใน PATH แล้ว ใช้ command เป็น settrade-mcp ได้ ตัวอย่างนี้เปิดเฉพาะ demo และปิดเครื่องมือซื้อขาย:

~~~toml
[mcp_servers.settrade]
command = "settrade-mcp"
args = ["--profile", "demo", "--modules", "market,analytics,account,system", "--read-only"]
~~~

Grok Build จะเริ่ม process เมื่อเชื่อมต่อ MCP แล้วสื่อสารผ่าน stdin/stdout โดยตรง ไม่มี URL หรือ Authorization Header สำหรับ stdio เมื่อแก้โค้ดหรือ config ให้ restart หรือ reconnect MCP เพื่อโหลดค่าใหม่

Grok Bot รองรับ local stdio process บน Bot cloud computer ให้เพิ่ม local stdio server ใน MCP configuration ของ Bot และติดตั้งแพ็กเกจพร้อมไฟล์ `~/.settrade/config.toml` ใน runtime นั้นด้วย ไฟล์ config บน laptop จะไม่ถูกส่งไปให้อัตโนมัติ รูปแบบการเริ่ม process ยังคงเป็น `settrade-mcp --profile demo --modules all --read-only`; อย่าใส่ credentials ใน MCP config, command line arguments หรือข้อความสนทนา ดูรายละเอียด transport ที่ [เอกสาร Grok Bot MCP](https://docs.grok.com/grok-bot/mcp)

เมื่อเชื่อมต่อสำเร็จ เครื่องมืออ่านข้อมูลจะปรากฏตาม modules ที่เลือก เครื่องมือส่ง/ยกเลิกคำสั่งจะไม่ปรากฏตามค่าเริ่มต้น แม้เลือก `--profile live` ก็ตาม `--read-only` เป็นการระบุค่าเริ่มต้นอย่างชัดเจน ต้องใช้ `--enable-trading` จึงจะมี place_equity_order, cancel_equity_order, place_derivatives_order และ cancel_derivatives_order ใน tool list และใช้สอง flag นี้พร้อมกันไม่ได้

## MCP clients ที่รองรับ

ตัว server ใช้ standard MCP stdio จึงเชื่อมต่อได้กับ Grok Bot, Grok Build, Claude Code, Claude Desktop, Codex, Cursor, VS Code + Copilot, Hermes Agent, OpenClaw, Gemini CLI, Zed, Cline และ Continue ซึ่งเอกสารของ host เหล่านี้ระบุการรองรับ local/stdio MCP หรือใช้ config รูปแบบมาตรฐานร่วมกัน รายละเอียดคำสั่งและไฟล์ config ของแต่ละ host อยู่ใน [คู่มือ Client Compatibility](docs/CLIENT_COMPATIBILITY.md)

stdio จะเริ่ม process บนเครื่องหรือ runtime ที่เปิด host อยู่ ต้องติดตั้งแพ็กเกจและวาง `~/.settrade/config.toml` ที่ runtime เดียวกันด้วย Grok Build แยกจาก Grok Bot ส่วน ChatGPT Web ไม่ได้อ่าน `~/.codex/config.toml` ในเครื่องโดยอัตโนมัติ

## เริ่ม MCP ด้วย CLI

เริ่ม read-only server สำหรับ market และ account:

~~~powershell
settrade-mcp --profile demo --modules market,analytics,account,system --read-only
~~~

เปิดเครื่องมืออ่านทุกกลุ่มสำหรับ demo (ค่าเริ่มต้น):

~~~powershell
settrade-mcp --profile demo --modules all
~~~

อ่านข้อมูลบัญชี live โดยไม่เปิดเครื่องมือซื้อขาย:

~~~powershell
settrade-mcp --profile live --modules all
~~~

เปิดเครื่องมือส่งคำสั่งเมื่อเจ้าของบัญชีอนุญาตให้ซื้อขาย:

~~~powershell
settrade-mcp --profile demo --modules all --enable-trading
settrade-mcp --profile live --modules all --enable-trading
~~~

หรือเริ่ม MCP ผ่าน CLI หลัก:

~~~powershell
settrade mcp --profile demo --modules all --read-only
~~~

ค่า profile เริ่มต้นคือ demo ส่วน --modules รับ all หรือรายการคั่นด้วย comma จาก market, analytics, equity, derivatives, account และ system ค่า log ของแอปเขียนลง stderr เพื่อไม่ปะปนกับ MCP protocol บน stdout

## MCP tools

| กลุ่ม | Tools |
|---|---|
| Market | get_quote, get_candles, get_orderbook, get_bids_offers, get_symbol_info, market_status |
| Analytics | multi_quote, get_technical_indicators, get_multi_symbol_indicators, get_support_resistance, get_volume_analysis |
| Equity | get_equity_orders, get_equity_portfolio, get_equity_trades, place_equity_order, cancel_equity_order |
| Derivatives | get_derivatives_positions, get_derivatives_orders, get_derivatives_trades, place_derivatives_order, cancel_derivatives_order |
| Account | get_account_info, get_account_snapshot, get_cash_balance, get_order_status |
| System | connector_status |

ข้อมูล bids/offers และ market_status ใช้ realtime MQTT ของ SDK และรอ snapshot แรกไม่เกิน 4 วินาทีโดยค่าเริ่มต้น market_status คืนข้อมูล exchange ที่ได้จริง พร้อมเวลา observed เป็น UTC; ไม่คำนวณวันหยุดหรือทำนายการเปิดตลาด get_symbol_info ใช้ข้อมูล quote เพราะ SDK v2 ไม่มี separate symbol-master method get_cash_balance คืน field ที่รู้จักเมื่อ broker ส่งมา พร้อมแนบ broker response เพื่อให้เห็นชื่อ field ที่แตกต่างกัน

`get_account_snapshot` อ่าน account info, positions, orders และ executions จากบัญชีที่เลือก พร้อมระบุผลสำเร็จหรือ error ของแต่ละ endpoint และทำเครื่องหมายเมื่อได้ข้อมูลเพียงบางส่วน การอ่านเป็นลำดับ ไม่ใช่ atomic snapshot จึงเป็นข้อมูลดิบจาก broker ไม่ใช่บัญชีที่กระทบยอดแล้วหรือรายงาน P&L ส่วนเครื่องมือ trades คืน executions ตามที่ broker ส่งมา โดยอาจมี `matchAmount`, `matchFeeInclVat` และ `entryDate` เมื่อข้อมูลต้นทางมีให้ อย่าตีความรายการ trade ว่างว่าไม่มีธุรกรรมในช่วงที่ endpoint ไม่ได้คืนมา

Technical tools เรียก candles จาก Settrade แล้วคำนวณ SMA(20), EMA(20), RSI(14), MACD(12,26,9), Bollinger Bands(20,2), ช่วง high/low และสรุป volume ด้วย Decimal arithmetic ผลลัพธ์ระบุ interval พร้อมเวลา candle ล่าสุดแบบ UTC เมื่อ timestamp จาก SDK เป็น Unix time ค่าตัวเลขจาก analytics ส่งเป็น decimal strings; indicator ที่มีประวัติไม่พอจะเป็น null ส่วน period high/low เป็นค่าที่สังเกตได้ ไม่ใช่แนวรับ/แนวต้านที่รับประกันผลลัพธ์ เครื่องมือไม่ได้สร้างสัญญาณซื้อขาย

SDK 2.3.0 เปลี่ยน numeric response fields บางรายการเป็น `DecimalValueDto` ซึ่งมี `value` และ `decimalPlaces` โปรเจกต์ patch ตัว response parser ของ SDK เพื่ออ่าน JSON fractional numbers เป็น Python `Decimal` ก่อน SDK ส่งผลกลับ และ serializer เก็บค่าเหล่านี้เป็น decimal strings พร้อมคง field `decimalPlaces` ไว้ ส่วน API ที่ SDK ส่งเป็น Python float มาแล้วจะสร้าง Decimal จากข้อความของ float ซึ่งช่วยหลีกเลี่ยง float arithmetic ในการคำนวณ แต่ไม่สามารถกู้ digits ที่ upstream SDK สูญเสียไปก่อนหน้าได้

ข้อมูลปฏิทินอย่าง `is_trading_day`, `next_trading_day`, `market_holidays`, `trading_sessions` และ corporate actions เช่น XD/XR/XW/XM ยังไม่เชื่อมต่อในเวอร์ชันนี้ หน้า Stock Calendar ยืนยันชนิดข้อมูลและตัวกรอง แต่ไม่ได้ยืนยัน public API ที่อนุญาตให้ดึง machine-readable data; โปรเจกต์จึงไม่ scrape หน้าเว็บและไม่เดาวันหยุดจากวันในสัปดาห์ `connector_status` รายงานสถานะ process ในเครื่องเท่านั้น และยังไม่มี `api_status` เพราะไม่พบ health endpoint ที่รองรับจาก SDK Portfolio performance, volatility และ stress test จะตามหลังการยืนยัน account endpoints และนิยาม cash flow, cost, fee และ realized P/L ที่ชัดเจน

เครื่องมือเขียนคำสั่งมีคำเตือนใน description และผลลัพธ์ แต่คำเตือน MCP เป็นเพียง hint สำหรับ client ให้ตรวจ profile, symbol, side, ราคา, จำนวน และสถานะบัญชีก่อนทุกครั้ง คำสั่งที่ส่งไป broker อาจเกิดผลทางการเงินจริง

เมื่อเลือก `validity_type="GTD"` ในเครื่องมือส่งคำสั่งหุ้นหรืออนุพันธ์ ต้องระบุ `valid_till_date="YYYY-MM-DD"` ด้วย ระบบส่งวันที่นี้ไปยังพารามิเตอร์ equity `valid_till_date` หรือ derivatives `validity_date_condition` ของ SDK ถ้าเป็น validity ชนิดอื่นต้องไม่ใส่วันหมดอายุ โบรกเกอร์ยังเป็นผู้ตัดสินว่าวันที่และคำสั่งใช้ได้หรือไม่ และยังไม่ได้ยืนยันด้วยการส่งคำสั่งบัญชีจริง

## Error handling

ทุก tool handler จับ exception จาก Settrade SDK, HTTP และ network แล้วคืนผลในรูปแบบ:

~~~json
{
  "success": false,
  "error": {
    "code": "NETWORK_ERROR",
    "message": "ไม่ทราบว่าคำสั่งซื้อขายหรือยกเลิกสำเร็จหรือไม่ ตรวจสอบสถานะคำสั่งกับโบรกเกอร์ก่อนดำเนินการต่อ ห้ามส่งซ้ำอัตโนมัติ",
    "detail": "sanitized broker or SDK message",
    "retryable": false,
    "outcome_unknown": true
  }
}
~~~

| Code | Retryable | วิธีแก้ |
|---|---:|---|
| AUTH_FAILED | false | ตรวจ App ID, App Secret, App Code และสิทธิ์ของ credentials ใน config local |
| SESSION_EXPIRED | เฉพาะอ่านข้อมูล | server re-login และ retry คำสั่งหนึ่งครั้ง หากยังผิดพลาดให้ restart MCP และตรวจสถานะ order ก่อนสั่งซ้ำ |
| RATE_LIMITED | เฉพาะอ่านข้อมูล | รอให้ quota คืน แล้วลดจำนวนการเรียกซ้ำ |
| INSUFFICIENT_BALANCE | false | ตรวจ cash, credit หรือ margin กับโบรกเกอร์ แล้วเปลี่ยนจำนวนคำสั่งตามความเหมาะสม |
| INVALID_ORDER | false | ตรวจ symbol, side, volume, price, order type และ validity |
| ORDER_REJECTED | false | อ่าน sanitized detail และตรวจข้อกำหนด risk ของโบรกเกอร์หรือตลาด |
| PERMISSION_DENIED | false | ขอให้โบรกเกอร์ตรวจสิทธิ์ key, account และประเภทการซื้อขาย |
| NETWORK_ERROR | เฉพาะอ่านข้อมูล | ตรวจ internet หากเป็นคำสั่งซื้อขาย ผลลัพธ์อาจไม่แน่ชัด ต้องตรวจ orders และ executions จากโบรกเกอร์ก่อนดำเนินการต่อ |
| CONFIG_ERROR | false | ใช้ settrade config validate และแก้ไฟล์ profile ที่เลือก |
| UNKNOWN_ERROR | false | เก็บ code และ sanitized detail ไว้ตรวจสอบ ห้ามแนบ credentials |

Error detail ถูกตัดความยาวและกรอง credential, account number ที่ตั้งไว้ รวมถึงคำอย่าง PIN, secret, token และ authorization ก่อนคืนผล เครื่องมือไม่ log raw error; log ระบุเฉพาะ error code ส่วน error ระดับ rate limit ใช้ warning และ auth/config ใช้ error

Error จากเครื่องมือส่ง/ยกเลิกคำสั่งทุกตัวมี `retryable: false` แม้ error code เดียวกันจากเครื่องมืออ่านจะ retry ได้ กรณี `NETWORK_ERROR` หรือ `UNKNOWN_ERROR` จากการเขียนจะมี `outcome_unknown: true` ด้วย ห้ามสรุปว่าคำสั่งแรกถูกปฏิเสธเพียงเพราะไม่ได้รับคำตอบ

ถ้า account endpoint ตอบ `Account not found` ระบบจะ map เป็น `CONFIG_ERROR`; ให้ตรวจ account number ใน config และสิทธิ์จาก broker ด้วยตนเอง ส่วน HTTP 404 อื่นจะไม่ถูกจัดเป็น `INVALID_ORDER` โดยอัตโนมัติ เว้นแต่ข้อความระบุปัญหา order หรือ field ของคำสั่ง

## Session และ rate limit

MCP process เก็บ Investor object เดียวและ reuse access session ของ SDK SDK v2 จัดการ token refresh ก่อนหมดอายุ เมื่อ API ตอบ session/token expired ระบบพยายาม login ใหม่หนึ่งครั้งแล้ว retry operation หนึ่งครั้ง ไม่ retry คำสั่งเพราะ network failure เพื่อป้องกันการส่ง order ซ้ำโดยไม่ตั้งใจ

มี per-process limiter ไม่เกิน 4 calls ต่อวินาทีและ 55 calls ต่อนาที และเปิด auto queue ของ SDK ไว้ด้วย limits จริงอาจแตกต่างตาม broker และ credentials เมื่อ Settrade ตอบ rate limit จะคืน RATE_LIMITED

SDK HTTP request มี connect timeout 3.05 วินาทีและ read timeout 8 วินาที เพื่อไม่ให้การเชื่อมต่อค้างไม่มีกำหนด

ตอน startup ระบบตรวจ login และเรียก account-info สำหรับ account number ที่ตั้งไว้เพื่อตรวจสิทธิ์อ่านเท่าที่ทำได้ การตรวจนี้ยืนยันสิทธิ์ส่ง order ไม่ได้ สิทธิ์ซื้อขายขึ้นกับ broker และผลตอบกลับจากคำสั่งจริง

Sandbox account endpoints อาจมีข้อมูลไม่ครบหรือขึ้นกับ broker ให้ยืนยันผลอ่านบัญชีกับ broker และอย่าคิดยอดเงิน positions, executions, fees หรือ P&L ที่ไม่มีข้อมูลเป็นศูนย์

## ความปลอดภัยและ Algo Trading

- server เริ่มเป็น read-only ทั้ง demo และ live; ระบุ `--enable-trading` เฉพาะเมื่อจำเป็นต้องใช้เครื่องมือส่งคำสั่ง
- profile live พร้อม `--enable-trading` สามารถส่งคำสั่งจริงได้ ตรวจ account และ args ให้ครบก่อนทุกคำสั่ง
- PIN, App Secret และ App ID ไม่อยู่ใน tool schema หรือ tool result และ SDK file logging ถูกปิด
- MCP ไม่ได้ sandbox host; ถ้า agent มี shell หรือ filesystem access ใน OS account/runtime เดียวกัน อาจอ่าน `~/.settrade/config.toml` ได้ ใช้ file permissions และ host access controls ที่จำกัดสิทธิ์
- อย่าเพิ่ม secret ลง Git, shell command, prompt, screenshot, issue หรือ log ภายนอก
- Settrade pre-trade controls และสิทธิ์ของ broker ยังมีผล แต่ไม่ได้แทนการทบทวนคำสั่งและ risk limit ของคุณ
- ระบบนี้ไม่ใช่คำแนะนำการลงทุน ตรวจคำสั่งและสถานะกับแอปของโบรกเกอร์ด้วยตนเอง
- เมื่อ order write ได้ผลไม่ชัดเจน ให้เรียกดู order status ก่อนพิจารณาส่งคำสั่งใหม่

รายละเอียดแนวทางสำหรับ agent อยู่ใน [AI Use Policy](AI_USE_POLICY.md)

## GitHub Actions และ Releases

- `CI` ทำงานเมื่อ push เข้า `main`, เปิด pull request เข้า `main` หรือสั่ง `workflow_dispatch` โดย build package, ติดตั้ง wheel, ตรวจ dependencies, รัน unit tests และ compile source บน Python 3.11–3.13
- `Release` ทำงานเมื่อ push tag ที่ขึ้นต้นด้วย `v` จากนั้น build wheel และ source distribution แล้วสร้าง GitHub pre-release พร้อมแนบไฟล์เหล่านั้น
- เวอร์ชันใน `pyproject.toml` ต้องตรงกับ tag เช่น `0.1.1` ใช้ tag `v0.1.1`
- Release ยังเป็น pre-release เพราะการตรวจใน CI ไม่ได้เชื่อมต่อหรือส่งคำสั่งไปยังบัญชี Settrade จริง

## Security และคุณภาพ

- GitHub Actions CI build package, ตรวจ dependency consistency และ compile source โดยไม่ใช้ credentials
- Dependency Review ตรวจ dependency ที่เปลี่ยนใน pull request และ fail เมื่อพบช่องโหว่ระดับ High ขึ้นไป
- Dependency graph, Dependabot alerts และ Dependabot security updates เปิดใช้แล้ว; Dependabot ตรวจ Python packages และ GitHub Actions รายสัปดาห์ และสร้าง PR เมื่อพบ patch สำหรับ dependency ที่มีช่องโหว่
- CodeQL ใช้ default setup ของ GitHub สแกน Python บน public repository
- เปิด GitHub secret scanning และ private vulnerability reporting สำหรับ public repository แล้ว
- [SECURITY.md](SECURITY.md) ระบุวิธีรายงานช่องโหว่; ห้ามใส่ credentials, PIN หรือข้อมูลบัญชีใน issue สาธารณะ
- ตัวเลือก AI Scan และ Agentic Autofix ใน GitHub settings ใช้ AI credits จึงไม่ได้เปิดเป็นค่าเริ่มต้น
- ไม่เปิด repository-level push protection เพราะ GitHub ระบุว่าต้องใช้ GitHub Secret Protection ซึ่งเป็นฟีเจอร์แบบมีค่าใช้จ่าย

ตรวจสอบและเปลี่ยนสถานะการป้องกันของ repository ได้ที่ [GitHub Security and analysis settings](https://github.com/BlackOceanX/settrade-agent-kit/settings/security_analysis) ฟีเจอร์ที่ต้องใช้ GitHub Advanced Security/Secret Protection แบบชำระเงินจะไม่เปิดใช้

## โครงสร้าง

~~~text
packages/
  core/settrade_core/       Config, Investor wrapper, exceptions, error mapping
  mcp/settrade_mcp/         stdio server, safety checks and MCP tools
  cli/settrade_cli/         settrade config and mcp commands
skills/                     Agent Skills by tool group
examples/                   Example local config
~~~

## อ้างอิง

- [Settrade Open API](https://developer.settrade.com/open-api)
- [Settrade SDK v2 package](https://pypi.org/project/settrade-v2/)
- [Official MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk)
- [Grok Bot MCP support](https://docs.grok.com/grok-bot/mcp)
- [Supported MCP clients and setup examples](docs/CLIENT_COMPATIBILITY.md)
