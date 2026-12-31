import time
import random
from datetime import datetime
from playwright.sync_api import sync_playwright

# ================= 1. 雙房型追蹤設定區 =================
WINDOW_1_DAY = "28"
WINDOW_2_DAY = "28"

# 每次切換視窗刷新的間隔秒數
MIN_INTERVAL = 10
MAX_INTERVAL = 15

# 安全開關：True = 偵測到空房立刻自動送出訂單；False = 測試模式
AUTO_SUBMIT = True

# ================= 2. 訂房人資料區 =================
USER_INFO = {
    "phone": "0928198030",
    "id_number": "P122886794",
    "name": "changsb",
    "birth_year": "1982",
    "birth_month": "9",     # 0=1月, 9=10月, 11=12月
    "birth_day": "4",
    "email": "changsb1111@gmail.com",
    "payment": "信用卡",
}
# ====================================================


def alert_beep():
    for _ in range(3):
        print("\a", end="", flush=True)
        time.sleep(0.3)


def safe_reload(page, window_name):
    """安全重新整理，避免網站卡頓逾時導致程式崩潰"""
    try:
        page.reload(wait_until="domcontentloaded", timeout=30000)
    except Exception:
        now = datetime.now().strftime("%H:%M:%S")
        print(f"⚠️ [{now}] 【{window_name}】網頁刷新逾時，略過本次並繼續監控...")


def book_room(page, day_link, window_name):
    """執行搶訂與自動填表流程"""
    now = datetime.now().strftime("%H:%M:%S")
    try:
        day_link.first.click()

        page.get_by_role("textbox", name="請輸入手機號碼").fill(USER_INFO["phone"])
        page.get_by_role(
            "checkbox",
            name="本人已完整閱讀本告知函內容，勾選表示本人同意本告知函之內容"
        ).check()
        page.get_by_role("button", name="確認訂房").click()

        page.get_by_role("textbox", name="請輸入身分證字號").fill(USER_INFO["id_number"])
        page.get_by_role("textbox", name="請輸入真實姓名/公司名稱").fill(USER_INFO["name"])

        page.locator("#htx_birthday_display").click()
        page.get_by_label("Select year").select_option(USER_INFO["birth_year"])
        page.get_by_label("Select month").select_option(USER_INFO["birth_month"])
        page.get_by_role("link", name=USER_INFO["birth_day"], exact=True).click()

        page.get_by_role("textbox", name="請輸入Email信箱").fill(USER_INFO["email"])
        page.get_by_role("radio", name=USER_INFO["payment"]).check()

        if AUTO_SUBMIT:
            page.once("dialog", lambda dialog: dialog.accept())
            page.get_by_role("button", name="確認訂單").click()
            print(f"🎉 [{now}] 【{window_name}】已自動送出訂單！停止所有監控，請立刻查看畫面！")
        else:
            print(f"🛑 [{now}] 【{window_name}】測試模式：資料已填完，請手動確認送出！")
        return True

    except Exception as e:
        print(f"⚠️ [{now}] 【{window_name}】搶訂中斷（可能瞬間被搶走）：\n{e}")
        return False


def run():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)

        ctx1 = browser.new_context()
        ctx2 = browser.new_context()
        page1 = ctx1.new_page()
        page2 = ctx2.new_page()

        url = "https://tpsr.forest.gov.tw/TPSOrder/wSite/index.do?action=indexPage"
        print("🌐 正在開啟兩個獨立的太平山莊訂房視窗...")
        page1.goto(url, wait_until="domcontentloaded")
        page2.goto(url, wait_until="domcontentloaded")

        for pg in (page1, page2):
            try:
                pg.get_by_role("link", name="關閉").click(timeout=2000)
            except Exception:
                pass

        print("\n" + "=" * 60)
        print("👉 請分別在【兩個瀏覽器視窗】完成以下準備動作：")
        print("   1. 兩個視窗都各自輸入驗證碼並點擊「線上訂房」")
        print("   2. 視窗 1：點進【第一種房型】的目標月份月曆")
        print("   3. 視窗 2：點進【第二種房型】的目標月份月曆")
        input("👉 兩個視窗都停在月曆畫面後，請回到這裡按 Enter 開始雙重監控...")
        print("=" * 60 + "\n")

        targets = [
            {"name": "視窗1", "page": page1, "day": WINDOW_1_DAY},
            {"name": "視窗2", "page": page2, "day": WINDOW_2_DAY},
        ]

        check_count = 0
        booked = False

        while not booked:
            for t in targets:
                check_count += 1
                now = datetime.now().strftime("%H:%M:%S")
                pg = t["page"]
                day = t["day"]
                w_name = t["name"]

                # 檢查是否逾時被踢回首頁
                if pg.get_by_role("textbox", name="請輸入驗證碼").is_visible():
                    alert_beep()
                    print(f"⚠️ [{now}] 【{w_name}】連線逾時被踢回首頁！")
                    input(f"👉 請在【{w_name}】重新輸入驗證碼並回到月曆畫面，完成後按 Enter 繼續...")
                    continue

                # 檢查目標日期是否有空房
                day_link = pg.get_by_role("link", name=day, exact=True)
                if day_link.count() > 0 and day_link.first.is_visible():
                    alert_beep()
                    print(f"🔥 [{now}] 【{w_name}】發現 {day} 號有空房！立刻開始搶訂！")
                    if book_room(pg, day_link, w_name):
                        booked = True
                        break
                    else:
                        safe_reload(pg, w_name)
                else:
                    wait_sec = random.uniform(MIN_INTERVAL, MAX_INTERVAL)
                    print(f"🔍 [{now}] 第 {check_count} 次檢查：【{w_name}】{day} 號無空房，{wait_sec:.1f} 秒後檢查下一個視窗...")
                    safe_reload(pg, w_name)
                    time.sleep(wait_sec)

        input("\n監控已結束，確認完畢後請按 Enter 鍵關閉所有視窗...")
        ctx1.close()
        ctx2.close()
        browser.close()


if __name__ == "__main__":
    run()
