# Settrade Agent Kit

[![CI](https://github.com/BlackOceanX/settrade-agent-kit/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/BlackOceanX/settrade-agent-kit/actions/workflows/ci.yml)
[![Latest release](https://img.shields.io/github/v/release/BlackOceanX/settrade-agent-kit?include_prereleases)](https://github.com/BlackOceanX/settrade-agent-kit/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

MCP Server, CLI และ Agent Skills สำหรับ Settrade Open API โดยใช้ Python 3.11+ และ SDK ทางการ settrade-v2

อ่าน [AI Use Policy](AI_USE_POLICY.md) ก่อนเปิดให้ agent เรียก tools ที่ส่งคำสั่งซื้อขาย โปรเจกต์เผยแพร่ภายใต้ [MIT License](LICENSE)

โปรเจกต์นี้ออกแบบให้รันเป็น process ในเครื่องผ่าน stdio เป็นหลัก มี profile ให้เลือกเพียง demo และ live ค่า App ID, App Secret และ PIN อ่านจากไฟล์ local แล้วใช้ภายใน process เท่านั้น ไม่มี Authorization Header ที่ client ต้องส่ง และไม่มี tool argument สำหรับ credentials

## ความสามารถ

- MCP stdio server แบ่ง tools เป็น market, equity, derivatives และ account
- ตั้งค่า demo/live แยกกันใน ~/.settrade/config.toml
- ใช้ Settrade Investor session ซ้ำระหว่าง tool calls และ re-login พร้อม retry หนึ่งครั้งเมื่อ session หมดอายุ
- คืน structured error สำหรับข้อผิดพลาดจาก SDK, HTTP และ network
- ปิด write tools ด้วย --read-only
- จำกัดคำขอใน process ไว้ต่ำกว่า default quota ของ SDK และเปิด SDK auto queue
- ปิด SDK file logger เพื่อไม่เก็บ raw broker error ลงไฟล์
- มี CLI สำหรับสร้างและตรวจ local config
- มี skills แยกตามกลุ่ม tools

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

## Quick Start: Grok Bot ผ่าน stdio

ติดตั้งแพ็กเกจและ config บนเครื่องเดียวกับที่ Grok ใช้เปิด stdio process แล้วเพิ่ม server ใน MCP configuration ของ Grok:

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
args = ["--profile", "demo", "--modules", "market,equity,derivatives,account", "--read-only"]
~~~

Grok จะเริ่ม process เมื่อเชื่อมต่อ MCP แล้วสื่อสารผ่าน stdin/stdout โดยตรง ไม่มี URL หรือ Authorization Header สำหรับ stdio เมื่อแก้โค้ดหรือ config ให้ restart หรือ reconnect MCP เพื่อโหลดค่าใหม่

สำหรับ Grok Bot ที่รัน MCP บนเครื่อง cloud ต้องติดตั้งแพ็กเกจและ config ใน runtime นั้นด้วย ไฟล์ ~/.settrade/config.toml บน laptop จะไม่ถูกส่งไปให้อัตโนมัติ อย่าใส่ credentials ใน mcp config, command line arguments หรือข้อความสนทนา

เมื่อเชื่อมต่อสำเร็จ เครื่องมืออ่านข้อมูลจะปรากฏตาม modules ที่เลือก หากใช้ --read-only จะไม่มี place_equity_order, cancel_equity_order, place_derivatives_order หรือ cancel_derivatives_order ใน tool list

## เริ่ม MCP ด้วย CLI

เริ่ม read-only server สำหรับ market และ account:

~~~powershell
settrade-mcp --profile demo --modules market,account --read-only
~~~

เปิด tools ทุกกลุ่มสำหรับ demo:

~~~powershell
settrade-mcp --profile demo --modules all
~~~

เลือก live โดยตั้งใจและเปิด tools ซื้อขาย:

~~~powershell
settrade-mcp --profile live --modules all
~~~

หรือเริ่ม MCP ผ่าน CLI หลัก:

~~~powershell
settrade mcp --profile demo --modules all --read-only
~~~

ค่า profile เริ่มต้นคือ demo ส่วน --modules รับ all หรือรายการคั่นด้วย comma จาก market, equity, derivatives และ account ค่า log ของแอปเขียนลง stderr เพื่อไม่ปะปนกับ MCP protocol บน stdout

## MCP tools

| กลุ่ม | Tools |
|---|---|
| Market | get_quote, get_candles, get_orderbook, get_bids_offers, get_symbol_info |
| Equity | get_equity_orders, get_equity_portfolio, place_equity_order, cancel_equity_order |
| Derivatives | get_derivatives_positions, place_derivatives_order, cancel_derivatives_order |
| Account | get_account_info, get_cash_balance, get_order_status |

ข้อมูล bids/offers ใช้ realtime MQTT ของ SDK และรอ snapshot แรกไม่เกิน 4 วินาทีโดยค่าเริ่มต้น get_symbol_info ใช้ข้อมูล quote เพราะ SDK v2 ไม่มี separate symbol-master method get_cash_balance คืน field ที่รู้จักเมื่อ broker ส่งมา พร้อมแนบ broker response เพื่อให้เห็นชื่อ field ที่แตกต่างกัน

เครื่องมือเขียนคำสั่งมีคำเตือนใน description และผลลัพธ์ แต่คำเตือน MCP เป็นเพียง hint สำหรับ client ให้ตรวจ profile, symbol, side, ราคา, จำนวน และสถานะบัญชีก่อนทุกครั้ง คำสั่งที่ส่งไป broker อาจเกิดผลทางการเงินจริง

## Error handling

ทุก tool handler จับ exception จาก Settrade SDK, HTTP และ network แล้วคืนผลในรูปแบบ:

~~~json
{
  "success": false,
  "error": {
    "code": "SESSION_EXPIRED",
    "message": "Session หมดอายุและระบบ re-login ไม่สำเร็จ กรุณาตรวจสอบการเชื่อมต่อแล้ว restart MCP",
    "detail": "sanitized broker or SDK message",
    "retryable": true
  }
}
~~~

| Code | Retryable | วิธีแก้ |
|---|---:|---|
| AUTH_FAILED | false | ตรวจ App ID, App Secret, App Code และสิทธิ์ของ credentials ใน config local |
| SESSION_EXPIRED | true | server re-login และ retry คำสั่งหนึ่งครั้ง หากยังผิดพลาดให้ restart MCP และตรวจสถานะ order ก่อนสั่งซ้ำ |
| RATE_LIMITED | true | รอให้ quota คืน แล้วลดจำนวนการเรียกซ้ำ |
| INSUFFICIENT_BALANCE | false | ตรวจ cash, credit หรือ margin กับโบรกเกอร์ แล้วเปลี่ยนจำนวนคำสั่งตามความเหมาะสม |
| INVALID_ORDER | false | ตรวจ symbol, side, volume, price, order type และ validity |
| ORDER_REJECTED | false | อ่าน sanitized detail และตรวจข้อกำหนด risk ของโบรกเกอร์หรือตลาด |
| PERMISSION_DENIED | false | ขอให้โบรกเกอร์ตรวจสิทธิ์ key, account และประเภทการซื้อขาย |
| NETWORK_ERROR | true | ตรวจ internet และสถานะบริการ จากนั้นลองเรียกใหม่ |
| CONFIG_ERROR | false | ใช้ settrade config validate และแก้ไฟล์ profile ที่เลือก |
| UNKNOWN_ERROR | false | เก็บ code และ sanitized detail ไว้ตรวจสอบ ห้ามแนบ credentials |

Error detail ถูกตัดความยาวและกรองคำอย่าง PIN, secret, token และ authorization ก่อนคืนผล เครื่องมือไม่ log raw error; log ระบุเฉพาะ error code ส่วน error ระดับ rate limit ใช้ warning และ auth/config ใช้ error

## Session และ rate limit

MCP process เก็บ Investor object เดียวและ reuse access session ของ SDK SDK v2 จัดการ token refresh ก่อนหมดอายุ เมื่อ API ตอบ session/token expired ระบบพยายาม login ใหม่หนึ่งครั้งแล้ว retry operation หนึ่งครั้ง ไม่ retry คำสั่งเพราะ network failure เพื่อป้องกันการส่ง order ซ้ำโดยไม่ตั้งใจ

มี per-process limiter ไม่เกิน 4 calls ต่อวินาทีและ 55 calls ต่อนาที และเปิด auto queue ของ SDK ไว้ด้วย limits จริงอาจแตกต่างตาม broker และ credentials เมื่อ Settrade ตอบ rate limit จะคืน RATE_LIMITED

SDK HTTP request มี connect timeout 3.05 วินาทีและ read timeout 8 วินาที เพื่อไม่ให้การเชื่อมต่อค้างไม่มีกำหนด

ตอน startup ระบบตรวจ login และเรียก account-info สำหรับ account number ที่ตั้งไว้เพื่อตรวจสิทธิ์อ่านเท่าที่ทำได้ การตรวจนี้ยืนยันสิทธิ์ส่ง order ไม่ได้ สิทธิ์ซื้อขายขึ้นกับ broker และผลตอบกลับจากคำสั่งจริง

## ความปลอดภัยและ Algo Trading

- ใช้ --read-only ระหว่างพัฒนาและเมื่อให้ agent วิเคราะห์ข้อมูลเท่านั้น
- profile live สามารถส่งคำสั่งจริงได้ อย่าเลือก live จนกว่าจะตรวจ account และ args ครบ
- PIN, App Secret และ App ID ไม่อยู่ใน tool schema หรือ tool result และ SDK file logging ถูกปิด
- อย่าเพิ่ม secret ลง Git, shell command, prompt, screenshot, issue หรือ log ภายนอก
- Settrade pre-trade controls และสิทธิ์ของ broker ยังมีผล แต่ไม่ได้แทนการทบทวนคำสั่งและ risk limit ของคุณ
- ระบบนี้ไม่ใช่คำแนะนำการลงทุน ตรวจคำสั่งและสถานะกับแอปของโบรกเกอร์ด้วยตนเอง
- เมื่อ order write ได้ผลไม่ชัดเจน ให้เรียกดู order status ก่อนพิจารณาส่งคำสั่งใหม่

รายละเอียดแนวทางสำหรับ agent อยู่ใน [AI Use Policy](AI_USE_POLICY.md)

## GitHub Actions และ Releases

- `CI` ทำงานเมื่อ push เข้า `main`, เปิด pull request เข้า `main` หรือสั่ง `workflow_dispatch` โดย build package, ติดตั้ง wheel, ตรวจ dependencies และ compile source บน Python 3.11–3.13
- `Release` ทำงานเมื่อ push tag ที่ขึ้นต้นด้วย `v` จากนั้น build wheel และ source distribution แล้วสร้าง GitHub pre-release พร้อมแนบไฟล์เหล่านั้น
- เวอร์ชันใน `pyproject.toml` ต้องตรงกับ tag เช่น `0.1.0` ใช้ tag `v0.1.0`
- Release แรกเป็น pre-release เพราะการตรวจใน CI ไม่ได้เชื่อมต่อหรือส่งคำสั่งไปยังบัญชี Settrade จริง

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
