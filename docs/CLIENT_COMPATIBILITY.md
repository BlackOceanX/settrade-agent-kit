# MCP Client Compatibility

ตรวจเอกสาร host ที่เกี่ยวข้องเมื่อ 2026-12-19 คู่มือนี้ใช้ local MCP server ผ่าน `stdio` ซึ่ง host เปิด process แล้วรับส่งข้อความ MCP ผ่าน stdin/stdout

## ก่อนเชื่อมต่อ

1. ติดตั้ง Settrade Agent Kit ใน environment ที่ host เรียกใช้ได้ และเตรียมไฟล์ `~/.settrade/config.toml` บนเครื่องหรือ runtime เดียวกัน
2. หา path ของ executable หลังติดตั้ง: Windows ใช้ `.venv\Scripts\settrade-mcp.exe`; macOS/Linux ใช้ `.venv/bin/settrade-mcp`
3. ตั้งค่า host ให้เรียก executable แบบ absolute path พร้อม arguments ตัวอย่างสำหรับทดสอบ:

   ```text
   --profile demo --modules all --read-only
   ```

4. Restart/reconnect server ใน host แล้วตรวจว่ามี tools ขึ้นครบตาม modules

ห้ามใส่ App ID, App Secret, PIN หรือ account credentials ใน host config, env ของ MCP, command line, prompt หรือ Git; MCP process อ่านค่าเหล่านั้นจากไฟล์ local เอง

MCP ไม่ส่ง credentials ใน tool schema หรือผลลัพธ์ แต่ไม่ได้ sandbox host ที่เรียก process หาก host/agent มี shell หรือ filesystem access ใน OS account/runtime เดียวกัน ก็อาจอ่าน `~/.settrade/config.toml` ได้ ให้ใช้ file permissions และ host access controls ที่จำกัดสิทธิ์ โดยเฉพาะใน code agents ที่มี terminal tools

## Host support

| Host | Local stdio | วิธีตั้งค่า |
|---|---:|---|
| Claude Code | รองรับ | `claude mcp add` หรือ project `.mcp.json` |
| Claude Desktop | รองรับ | `claude_desktop_config.json` |
| Codex CLI / IDE / Desktop app | รองรับ | `codex mcp add` หรือ `~/.codex/config.toml` |
| Grok Build | รองรับ | Agents Window `mcp.json`; Terminal UI รองรับ `[mcp_servers]` และ `.cursor/mcp.json` |
| Grok Bot | รองรับ | เพิ่ม local stdio server ใน MCP configuration ของ Bot; process ทำงานบน Bot cloud computer |
| Cursor | รองรับ | `.cursor/mcp.json` |
| VS Code + GitHub Copilot | รองรับ | `.vscode/mcp.json` และ Agent mode |
| Hermes Agent | รองรับ | `hermes mcp add` |
| OpenClaw | รองรับ | `openclaw mcp add` หรือ `mcp.servers` config |
| Gemini CLI | รองรับ | `settings.json` → `mcpServers` |
| Zed | รองรับ | Settings → AI → MCP Servers หรือ `context_servers` |
| Cline | รองรับ | Cline MCP settings หรือ `cline mcp install` |
| Continue | รองรับ | MCP config (`mcpServers`) |

โดยหลักแล้ว MCP host อื่นที่เริ่ม child process และรองรับ MCP stdio ก็ใช้ server นี้ได้ แต่ชื่อในตารางคือ host ที่ตรวจสอบจากเอกสารทางการหรือเอกสารของโครงการ ณ วันที่ระบุ

Codex local MCP config ใช้กับ Codex CLI, IDE extension และ desktop app; ChatGPT Web ไม่ได้เปิด process จาก config ในเครื่องโดยตรง

## ใช้ path ของ executable

ตัวอย่างด้านล่างใช้ placeholder `<SETTRADE_MCP_EXECUTABLE>` ให้แทนด้วย absolute path ของ executable ในเครื่อง เช่น:

```text
Windows: C:\Users\YOUR_NAME\project\.venv\Scripts\settrade-mcp.exe
macOS/Linux: /Users/YOUR_NAME/project/.venv/bin/settrade-mcp
```

ค่า arguments ที่แนะนำสำหรับเริ่มต้น:

```json
["--profile", "demo", "--modules", "all", "--read-only"]
```

ถ้าจะเปิด order tools ต้องระบุ `--enable-trading` ชัดเจน (ใช้พร้อม `--read-only` ไม่ได้) การเลือก `--profile live` อย่างเดียวยังเป็น read-only ก่อนส่งคำสั่งจริงต้องให้ผู้ใช้ตรวจ account, symbol, side, price, volume และความเสี่ยงทุกครั้ง

## Claude Code

```bash
claude mcp add settrade -- /absolute/path/to/settrade-mcp --profile demo --modules all --read-only
```

ใช้ `/mcp` ใน Claude Code เพื่อตรวจสถานะ server และ tools

## Claude Desktop

เพิ่ม entry ใน `claude_desktop_config.json` (บน Windows ปกติอยู่ที่ `%APPDATA%\Claude\claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "settrade": {
      "command": "<SETTRADE_MCP_EXECUTABLE>",
      "args": ["--profile", "demo", "--modules", "all", "--read-only"]
    }
  }
}
```

บน Windows ให้ใช้ `\\` ใน JSON path เช่น `C:\\Users\\YOUR_NAME\\project\\.venv\\Scripts\\settrade-mcp.exe` จากนั้น quit และเปิด Claude Desktop ใหม่

## Codex

วิธี CLI:

```bash
codex mcp add settrade -- /absolute/path/to/settrade-mcp --profile demo --modules all --read-only
```

หรือใส่ใน `~/.codex/config.toml`:

```toml
[mcp_servers.settrade]
command = "<SETTRADE_MCP_EXECUTABLE>"
args = ["--profile", "demo", "--modules", "all", "--read-only"]
```

เปิด Codex TUI แล้วใช้ `/mcp` เพื่อตรวจการเชื่อมต่อ

## Cursor และ Grok Build

ใช้ JSON นี้ใน `.cursor/mcp.json` สำหรับ Cursor และ Grok Build Terminal UI; Grok Build Agents Window ใช้ไฟล์ `mcp.json` ของ workspace:

```json
{
  "mcpServers": {
    "settrade": {
      "command": "<SETTRADE_MCP_EXECUTABLE>",
      "args": ["--profile", "demo", "--modules", "all", "--read-only"]
    }
  }
}
```

ใน Grok Build Terminal UI เพิ่ม server ผ่าน `grok mcp add` หรือ `[mcp_servers.settrade]` ใน `config.toml` ได้เช่นกัน

## VS Code + GitHub Copilot

สร้าง `.vscode/mcp.json` ใน workspace:

```json
{
  "servers": {
    "settrade": {
      "type": "stdio",
      "command": "<SETTRADE_MCP_EXECUTABLE>",
      "args": ["--profile", "demo", "--modules", "all", "--read-only"]
    }
  }
}
```

ใช้ VS Code รุ่นที่รองรับ MCP และ Copilot Chat ใน Agent mode

## Hermes Agent

```bash
hermes mcp add settrade --command /absolute/path/to/settrade-mcp --args --profile demo --modules all --read-only
```

Hermes อาจแสดงรายการ tools ให้เลือกหลังเชื่อมต่อ; เลือกเฉพาะ tools ที่ต้องใช้

## OpenClaw

เพิ่ม entry ใน configuration ของ OpenClaw ภายใต้ `mcp.servers`:

```json5
{
  mcp: {
    servers: {
      settrade: {
        command: "<SETTRADE_MCP_EXECUTABLE>",
        args: ["--profile", "demo", "--modules", "all", "--read-only"]
      }
    }
  }
}
```

หลังบันทึกให้ตรวจด้วย `openclaw mcp doctor settrade --probe`

## Gemini CLI

เพิ่ม server ใน `settings.json` ของ Gemini CLI:

```json
{
  "mcpServers": {
    "settrade": {
      "command": "<SETTRADE_MCP_EXECUTABLE>",
      "args": ["--profile", "demo", "--modules", "all", "--read-only"]
    }
  }
}
```

## Zed

เพิ่มใน Zed settings ภายใต้ `context_servers`:

```json
{
  "context_servers": {
    "settrade": {
      "command": "<SETTRADE_MCP_EXECUTABLE>",
      "args": ["--profile", "demo", "--modules", "all", "--read-only"]
    }
  }
}
```

## Cline และ Continue

Cline รองรับ local MCP servers ผ่านหน้า MCP Servers หรือคำสั่ง `cline mcp install`; Continue รองรับ MCP config ใน `mcpServers` และทำงานใน Agent mode ทั้งคู่สามารถใช้ executable และ arguments ตามตัวอย่างด้านบน โปรดใช้ path แบบ absolute และดูเอกสาร host เพื่อเลือกตำแหน่ง config ของ version ที่ติดตั้ง

## Grok Bot: local กับ cloud runtime

Grok Bot รองรับ stdio โดย process ทำงานบน cloud computer ของ Bot; Settrade Agent Kit และ `~/.settrade/config.toml` จึงต้องอยู่ใน runtime นั้นด้วย Config บน Windows/macOS เครื่องผู้ใช้จะไม่ถูกส่งไปให้อัตโนมัติ รูปแบบ credentials ยังคงเหมือนเดิม: ใช้ไฟล์ local ของ process และไม่ส่ง key ผ่าน tool arguments

## เอกสารอ้างอิงของ host

- [Claude Code MCP](https://code.claude.com/docs/en/mcp) และ [MCP Python SDK: hosts](https://py.sdk.modelcontextprotocol.io/get-started/real-host/)
- [Codex MCP](https://learn.chatgpt.com/docs/extend/mcp)
- [Grok Build MCP](https://docs.grok.com/build/agents-window/mcp) และ [Grok Bot MCP](https://docs.grok.com/grok-bot/mcp) (ระบุว่า stdio ทำงานบน Bot cloud computer)
- [Hermes Agent MCP](https://hermesagent.com/docs/user-guide/features/mcp)
- [OpenClaw MCP](https://docs.openclaw.ai/tools/mcp)
- [Gemini CLI MCP](https://github.com/google-gemini/gemini-cli/blob/main/docs/tools/mcp-server.md)
- [Zed MCP](https://zed.dev/docs/ai/mcp)
- [Cline MCP](https://github.com/cline/cline/blob/main/docs/mcp/mcp-overview.mdx)
- [Continue MCP](https://docs.continue.dev/customize/deep-dives/mcp)
