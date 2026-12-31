import time
from datetime import datetime
from playwright.sync_api import sync_playwright

# ================= 1. 搶房設定區 (每次搶房改這裡就好) =================
WAIT_FOR_TIME = True        # True = 等到指定時間才開搶；False = 立刻執行 (測試用)
TARGET_TIME = "07:59:59"    # 開搶時間 (24小時制，例如 08:00:00)

ROOM_KEYWORD = "景觀四人套房(可加床)"  # 房型名稱關鍵字
TARGET_DAY = "28"                    # 要訂的日期 (只填「日」，例如 "25")

# 安全開關：
# False = 測試模式 (資料會全部填完，停在最後一步讓你檢查，不會真的送出訂單)
# True  = 實戰模式 (會自動點擊「確認訂單」並按下彈窗的「確定」完成訂房)
AUTO_SUBMIT = True

# ================= 2. 訂房人資料區 =================
USER_INFO = {
    "phone": "0928198030",
    "id_number": "P122886794",
    "name": "張舜斌",
    "birth_year": "1982",
    "birth_month": "9",     # 注意：網頁月份從 0 開始算 (0=1月, 9=10月, 11=12月)
    "birth_day": "4",
    "email": "changsb1111@gmail.com",
    "payment": "信用卡",
}
# ====================================================


def wait_until(target_time_str: str):
    """精準等待直到目標時間"""
    print(f"⏳ 程式已就緒，正在等待開搶時間 {target_time_str} ...")
    while True:
        now = datetime.now().strftime("%H:%M:%S")
        if now >= target_time_str:
            print(f"🚀 [{now}] 時間到！立刻送出搶房！")
            break
        time.sleep(0.05)


def run():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context()
        page = context.new_page()

        # 1. 開啟太平山莊訂房首頁
        print("🌐 正在開啟太平山莊訂房網頁...")
        page.goto("https://tpsr.forest.gov.tw/TPSOrder/wSite/index.do?action=indexPage")

        # 2. 自動關閉首頁公告彈窗 (若沒有公告則自動略過)
        try:
            page.get_by_role("link", name="關閉").click(timeout=3000)
            print("✅ 已關閉首頁公告")
        except Exception:
            pass

        # 3. 游標自動移到驗證碼欄位，請你先手動輸入
        captcha_box = page.get_by_role("textbox", name="請輸入驗證碼")
        captcha_box.click()

        print("\n" + "=" * 50)
        print("👉 請現在到瀏覽器中【輸入驗證碼】（輸入完先不要按「線上訂房」！）")
        input("👉 驗證碼輸入完成後，請回到這裡按 Enter 鍵...")
        print("=" * 50 + "\n")

        # 4. 等待開搶時間
        if WAIT_FOR_TIME:
            wait_until(TARGET_TIME)

        # 5. 點擊「線上訂房」
        page.get_by_role("button", name="線上訂房").click()

        try:
            # 6. 選擇房型
            print(f"🏠 正在選擇房型：{ROOM_KEYWORD} ...")
            page.get_by_role("listitem").filter(has_text=ROOM_KEYWORD).get_by_role("button").click()

            # 7. 選擇入住日期
            print(f"📅 正在選擇日期：{TARGET_DAY} 號 ...")
            page.get_by_role("link", name=TARGET_DAY, exact=True).click()

            # 8. 填寫手機號碼與勾選同意條款
            print("📱 正在填寫手機號碼並確認訂房...")
            page.get_by_role("textbox", name="請輸入手機號碼").fill(USER_INFO["phone"])
            page.get_by_role(
                "checkbox",
                name="本人已完整閱讀本告知函內容，勾選表示本人同意本告知函之內容"
            ).check()
            page.get_by_role("button", name="確認訂房").click()

            # 9. 填寫訂房人詳細資料
            print("📝 正在自動填寫個人資料...")
            page.get_by_role("textbox", name="請輸入身分證字號").fill(USER_INFO["id_number"])
            page.get_by_role("textbox", name="請輸入真實姓名/公司名稱").fill(USER_INFO["name"])

            # 選擇生日
            page.locator("#htx_birthday_display").click()
            page.get_by_label("Select year").select_option(USER_INFO["birth_year"])
            page.get_by_label("Select month").select_option(USER_INFO["birth_month"])
            page.get_by_role("link", name=USER_INFO["birth_day"], exact=True).click()

            # 填寫 Email 與付款方式
            page.get_by_role("textbox", name="請輸入Email信箱").fill(USER_INFO["email"])
            page.get_by_role("radio", name=USER_INFO["payment"]).check()

            # 10. 最後送出控制
            if AUTO_SUBMIT:
                print("⚡ 實戰模式：正在送出最終訂單...")
                page.once("dialog", lambda dialog: dialog.accept())
                page.get_by_role("button", name="確認訂單").click()
                print("🎉 已送出訂單！請查看瀏覽器畫面確認訂房結果。")
            else:
                print("🛑 測試模式：所有欄位皆已自動填寫完成！")
                print("👉 請檢查瀏覽器畫面是否正確；若要正式搶房，請將程式內的 AUTO_SUBMIT 改為 True。")

        except Exception as e:
            print(f"⚠️ 執行過程中斷（可能是驗證碼錯誤、該日期無空房或系統忙碌）：\n{e}")

        input("\n完成後請按 Enter 鍵關閉瀏覽器...")
        context.close()
        browser.close()


if __name__ == "__main__":
    run()
