# nycu-e3：讓你的 AI 看得到 E3

裝好之後，直接問 AI「我有什麼要交」「統計學有哪些講義」，它會去 E3 查。給陽明交大的學生用，**非官方**，跟學校沒有關係。

只能讀：看期限、公告、教材，下載講義。程式裡沒有交作業的功能。

## 你用的是哪一個

| 你用的 | 可以嗎 | 測過了嗎 |
|---|---|---|
| Claude Code | 可以 | Linux 上測過，連過真的 E3 |
| Antigravity（Google） | 可以 | Linux 上測過，連過真的 E3 |
| ChatGPT 電腦版、Codex CLI | 照官方說明應該可以 | 還沒測 |
| Claude 電腦版（Windows、Mac） | 照官方說明應該可以 | 還沒測 |
| Claude、ChatGPT、Gemini 的**網頁版和手機版** | **不行** | |

網頁版和手機版只能連架在網路上的伺服器，連不到你的電腦。要支援它們，就要有人架一台伺服器保管大家的 E3 登入身分，出事會很嚴重，所以這個專案不做。

## 安裝

把這個網址貼給你的 AI（Claude Code / Antigravity / Cursor），它就會照下面的指令幫你裝。除了 Claude 電腦版，都要先有 Python 3.9 以上（Windows 常見指令是 `python` 或 `py -3`，若預設 `python3` 無法啟動請改用 `python`）。

**Claude Code**：在對話裡打

    /plugin marketplace add DrEthan9608/nycu-e3
    /plugin install nycu-e3@nycu-e3

**Antigravity**：在終端機跑

    git clone --depth 1 https://github.com/DrEthan9608/nycu-e3 ~/.local/share/nycu-e3
    agy plugin install ~/.local/share/nycu-e3/plugins/nycu-e3

**ChatGPT 電腦版、Codex CLI**：在終端機跑

    codex plugin marketplace add DrEthan9608/nycu-e3

再到 Codex 打 `/plugins`，或在 ChatGPT 電腦版的 Plugins 分頁安裝。

**Claude 電腦版**：到 [Releases](https://github.com/DrEthan9608/nycu-e3/releases) 下載 `nycu-e3.mcpb`，點兩下安裝。

## 登入

問 AI「E3 有什麼要交」。第一次它會在你的瀏覽器打開一個登入頁，網址開頭是 `http://127.0.0.1`，意思是這一頁在你自己的電腦上。輸入學號和 E3 密碼就好，不用開終端機。

**不要把密碼打在跟 AI 的對話裡。** 這個工具不會在對話裡問你密碼。

沒有瀏覽器的電腦可以用終端機登入：`python3 plugins/nycu-e3/server.py login`

## 你的帳號安全

- 密碼從你的電腦直接送到 `https://e3p.nycu.edu.tw`，不會存，AI 也看不到。登入方法跟官方 Moodle App 一樣。
- 登入頁只有你的電腦打得開，登入成功、打錯 5 次或過了 10 分鐘就會關掉。
- 存下來的是 E3 給的通行碼（token），在你的家目錄 `.config/nycu-e3/token.key`。它等於你的登入身分，不要傳給別人。（註：Linux / macOS 會自動把檔案權限鎖成只有自己能讀；Windows 上因系統權限機制不同，本機其他系統管理員帳號仍可能讀取該檔案。）
- 這個程式不會把通行碼給 AI 看，但**能讀你電腦檔案的 AI 還是有可能讀到它**。Claude Code 可以在設定擋掉：`"deny": ["Read(~/.config/nycu-e3/**)"]`。
- 你問到的期限、公告、課名會進到你跟 AI 的對話，也就是會送到那家公司。
- 不用了就跟 AI 說「登出 E3」，會刪掉這台電腦上的通行碼。學生帳號的「安全金鑰」頁是空白的（2026-12 試過），所以沒辦法自己在 E3 上把通行碼作廢。

不放心的話，全部的程式都在 [server.py](plugins/nycu-e3/server.py) 一個檔案裡，可以自己看，或請 AI 幫你檢查。

## 為什麼不能用單一入口登入

E3 擋掉了用單一入口拿通行碼的網址（`admin/tool/mobile/launch.php` 回 403，2026-12-21 試過）。用學號和 E3 密碼可以（2026-12-25 試過）。需要你自己貼上通行碼的工具，會卡在拿不到通行碼。

## 想要更多功能

[G36maid/moodle-mcp](https://github.com/G36maid/moodle-mcp) 支援更多學校，也能交作業。它的登入走同一個入口，但我們沒有在 E3 上試過它。[EM3](https://github.com/elvisdragonmao/EM3) 是給人看的 E3 網頁，這裡的登入方法參考它。

## 開發

    python3 tests/test_server.py
    python3 build.py

測試用的是假的 E3，不會連到學校。授權：MIT。
