# --- 1. 도구 불러오기 (import) ---
from flask import Flask, render_template, request, redirect
import requests  # 'requests'는 간단한 사이트용
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright # 'playwright'는 JS 동적 사이트용

# --- 2. 기본 설정 ---

# Flask 앱(우리 웹사이트) 만들기
app = Flask("JobScraper")

# '가짜 데이터베이스' (2번째 영상에서 배운 것!)
# 검색 결과를 임시 저장해서, 똑같은 검색을 또 할 때 스크래핑을 또 하지 않게 함 (속도 향상!)
db = {}

# '신분증' 헤더 (차단 방지용)
headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
}

# --- 3. 스크래퍼 함수 3개 만들기 ---

# (A) Berlin Startup Jobs (Playwright 사용!)
def scrape_berlin(keyword):
    """
    Playwright를 사용해 '동적 JS 렌더링' 사이트를 스크래핑합니다.
    """
    print(f"[{keyword}] 베를린 스크래핑 시작 (Playwright)...")
    
    # 플레이라이트 실행
    p = sync_playwright().start()
    browser = p.chromium.launch(headless=True) # headless=True: 브라우저 창 몰래 띄움
    page = browser.new_page()
    
    # 과제에서 준 URL로 이동
    page.goto(f"https://berlinstartupjobs.com/skill-areas/{keyword}/")
    
    # (선택사항) 페이지 로딩을 잠시 기다려줄 수 있음
    # page.wait_for_timeout(1000) # 1초
    
    # (예전에 찾았던) 일자리 '카드'들을 모두 찾음
    job_cards = page.query_selector_all("article.bjs-jl-item")
    
    jobs_list = []
    for card in job_cards:
        try:
            # (예전에 찾았던) 선택자(selector)로 정보 추출
            link_tag = card.query_selector("h2.bjs-jl-h2 a")
            title = link_tag.inner_text()
            link = "https://berlinstartupjobs.com" + link_tag.get_attribute("href")
            
            company_tag = card.query_selector("a.bjs-jl-c-logo")
            company = company_tag.inner_text()
            
            job_data = {
                "title": title.strip(),
                "company": company.strip(),
                "link": link
            }
            jobs_list.append(job_data)
        except Exception as e:
            print(f"    베를린 스크래핑 중 카드 1개 에러: {e}") # 카드 하나가 광고 등 다른 모양일 수 있음

    browser.close() # 브라우저 닫기 (중요!)
    p.stop()
    
    print(f"[{keyword}] 베를린 스크래핑 완료. {len(jobs_list)}개 찾음.")
    return jobs_list

# (B) Wework Remotely (Requests 사용)
def scrape_wework(keyword):
    """
    Requests를 사용해 '정적' 사이트를 스크래핑합니다. (훨씬 빠름!)
    """
    print(f"[{keyword}] 위워크 스크래핑 시작 (Requests)...")
    url = f"https://weworkremotely.com/remote-jobs/search?utf8=%E2%9C%93&term={keyword}"
    
    response = requests.get(url, headers=headers)
    soup = BeautifulSoup(response.content, "html.parser")
    
    # '개발자 도구'로 확인한 '일자리 카드' 선택자
    job_cards = soup.find_all("li", class_="feature")
    
    jobs_list = []
    for card in job_cards:
        try:
            # (wework 사이트에 맞는) 선택자로 정보 추출
            title = card.find("span", class_="title").text
            company = card.find("span", class_="company").text
            
            # a 태그가 여러 개일 수 있으니, 특정 링크를 잘 찾아야 함
            link_tag = card.find_all("a")[1] # 2번째 a 태그에 링크가 있음
            link = "https://weworkremotely.com" + link_tag["href"]
            
            job_data = {
                "title": title.strip(),
                "company": company.strip(),
                "link": link
            }
            jobs_list.append(job_data)
        except Exception as e:
            print(f"    위워크 스크래핑 중 카드 1개 에러: {e}")
            
    print(f"[{keyword}] 위워크 스크래핑 완료. {len(jobs_list)}개 찾음.")
    return jobs_list

# (C) Web3 Career (Requests 사용)
def scrape_web3(keyword):
    """
    Requests를 사용해 '정적' 사이트를 스크래핑합니다.
    """
    print(f"[{keyword}] Web3 스크래핑 시작 (Requests)...")
    url = f"https://web3.career/{keyword}-jobs"
    
    response = requests.get(url, headers=headers)
    soup = BeautifulSoup(response.content, "html.parser")
    
    # '개발자 도구'로 확인한 '일자리 카드' 선택자 (tbody 안의 tr)
    job_cards = soup.find("tbody").find_all("tr")
    
    jobs_list = []
    for card in job_cards:
        try:
            # (web3 사이트에 맞는) 선택자로 정보 추출
            link_tag = card.find("a", href=True)
            title = card.find("h3").text
            link = "https://web3.career" + link_tag["href"]
            
            # :nth-child(2) -> 2번째 td(칸)을 의미함
            company = card.select_one("td:nth-child(2) a").text
            
            job_data = {
                "title": title.strip(),
                "company": company.strip(),
                "link": link
            }
            jobs_list.append(job_data)
        except Exception as e:
            print(f"    Web3 스크래핑 중 카드 1개 에러: {e}")
            
    print(f"[{keyword}] Web3 스크래핑 완료. {len(jobs_list)}개 찾음.")
    return jobs_list

# --- 4. Flask '페이지(라우트)' 만들기 ---

# (A) 홈페이지 ("/")
@app.route("/")
def home():
    """
    사용자가 '내주소.com/'으로 접속하면 'home.html' 파일을 보여줌
    """
    return render_template("home.html")


# (B) 검색 결과 페이지 ("/search")
@app.route("/search")
def search():
    """
    사용자가 '내주소.com/search?keyword=python'으로 접속하면 실행됨
    """
    # 1. URL에서 'keyword' 값(예: 'python')을 가져옴
    keyword = request.args.get("keyword")

    # 2. (만약) 키워드가 없으면? -> 홈('/')으로 쫓아냄 (redirect)
    if not keyword:
        return redirect("/")
        
    # 3. (핵심!) '가짜 DB'에 이 키워드로 검색한 '기록'이 있는지 확인
    if keyword in db:
        # '기록'이 있으면? -> 스크래핑 또 하지 말고, 저장된 걸 씀! (빠름!)
        print(f"'{keyword}' (은)는 DB에 있습니다. (캐시 사용)")
        jobs = db[keyword]
    else:
        # '기록'이 없으면? -> 3개의 스크래퍼를 '전부' 실행 (느림!)
        print(f"'{keyword}' (은)는 DB에 없습니다. 스크래핑 시작...")
        berlin_jobs = scrape_berlin(keyword)
        wework_jobs = scrape_wework(keyword)
        web3_jobs = scrape_web3(keyword)
        
        # 3개 리스트를 '+'로 합쳐서 하나의 '큰 리스트'로 만듦
        jobs = berlin_jobs + wework_jobs + web3_jobs
        
        # '가짜 DB'에 '새 기록'으로 저장! (다음 검색을 위해)
        db[keyword] = jobs
    
    # 4. 'search.html'에게 이 '데이터'를 '전달'하면서 보여줌
    return render_template(
        "search.html", 
        keyword=keyword,            # HTML에서 {{ keyword }}로 쓸 수 있음
        jobs=jobs,                  # HTML에서 {{ jobs }}로 쓸 수 있음
        total=len(jobs)             # HTML에서 {{ total }}로 쓸 수 있음
    )

# --- 5. 서버 실행 ---
# 이 파이썬 파일을 직접 실행했을 때만 웹서버를 켬
if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0") # debug=True: 코드 고치면 서버 자동 재시작