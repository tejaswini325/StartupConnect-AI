"""Curated Indian startup dataset.

Two tiers, clearly separated in the app:
  VERIFIED    founders/startup facts checked against the public sources listed on each record (checked 2026-12-05).
  UNVERIFIED  real companies and founders from general knowledge that have NOT been checked against a source yet.
              They carry no source URLs, no funding stage and no LinkedIn links, and the UI labels them "Unverified".
Rule: a record may only be marked "verified" if it has at least one source URL (enforced in the seed + tests).
Never add emails here.
"""

CHECKED = "2026-12-05"


def src(url, title, publisher, supports):
    return {"url": url, "title": title, "publisher": publisher, "supports": supports}


def F(name, designation, **kw):
    return {"name": name, "designation": designation, **kw}


def U(name, website, domain, location, description, tags, founders):
    """Unverified record: nothing here has been checked against a source."""
    return {
        "name": name, "website": website, "domain": domain, "location": location, "stage": None,
        "description": description, "tags": tags, "verification": "unverified", "last_checked": None,
        "sources": [], "founders": [F(n, d, verification="unverified") for n, d in founders],
    }


VERIFIED = [
    {
        "name": "Sarvam AI", "website": "https://www.sarvam.ai", "domain": "AI/ML", "location": "Bengaluru",
        "stage": "Series A", "stage_note": "Per Lightspeed's portfolio page and the 2023 round; later rounds not checked.",
        "description": "Builds large language models and AI products for Indian languages, including voice.",
        "tags": ["llm", "nlp", "speech", "ml"], "verification": "verified", "last_checked": CHECKED,
        "sources": [
            src("https://sarvam.ai/about-us", "About us", "Sarvam AI (official)", "Founders and founding date (August 2023)"),
            src("https://techcrunch.com/2023/12/06/indias-sarvam-ai-raises-41-million-from-lightspeed-khosla-peak-xv", "India's Sarvam AI raises $41M", "TechCrunch", "Bengaluru headquarters, founders, focus on LLMs for Indian languages"),
            src("https://lsvp.com/?p=9201", "Sarvam AI portfolio page", "Lightspeed", "Funding stage: Series A"),
        ],
        "founders": [
            F("Vivek Raghavan", "Co-founder", verification="verified",
              education=["B.Tech, IIT Delhi", "PhD, Electrical and Computer Engineering, Carnegie Mellon University"],
              experience=["Previously worked at AI4Bharat (IIT Madras)", "Experience building India's digital public infrastructure"],
              sources=[
                  src("https://sarvam.ai/about-us", "About us", "Sarvam AI (official)", "Co-founder; public infrastructure experience"),
                  src("https://www.businesstoday.in/technology/news/story/meet-the-minds-behind-sarvam-ai-how-pratyush-kumar-and-vivek-raghavan-are-building-indias-sovereign-ai-stack-515472-2026-02-10", "Meet the minds behind Sarvam AI", "Business Today", "Education (IIT Delhi, PhD CMU)"),
                  src("https://techcrunch.com/2023/12/06/indias-sarvam-ai-raises-41-million-from-lightspeed-khosla-peak-xv", "India's Sarvam AI raises $41M", "TechCrunch", "Previously at AI4Bharat"),
              ]),
            F("Pratyush Kumar", "Co-founder & CEO", verification="verified",
              education=["B.Tech, IIT Bombay", "PhD, ETH Zurich"],
              experience=["Worked at Microsoft Research and IBM Research", "Previously worked at AI4Bharat (IIT Madras)"],
              sources=[
                  src("https://www.businesstoday.in/technology/news/story/meet-the-minds-behind-sarvam-ai-how-pratyush-kumar-and-vivek-raghavan-are-building-indias-sovereign-ai-stack-515472-2026-02-10", "Meet the minds behind Sarvam AI", "Business Today", "Role: CEO (Feb 2026)"),
                  src("https://www.digit.in/news/general/who-is-pratyush-kumar-how-sarvam-ai-is-outpacing-google-gemini-and-chatgpt-in-india-under-his-leadership.html", "Who is Pratyush Kumar?", "Digit", "Education; Microsoft Research and IBM Research"),
                  src("https://sarvam.ai/about-us", "About us", "Sarvam AI (official)", "Co-founder; led open-source AI efforts for Indian languages"),
              ]),
        ],
    },
    {
        "name": "Gnani.ai", "website": "https://www.gnani.ai", "domain": "AI/ML", "location": "Bengaluru",
        "stage": None, "stage_note": "Raised INR 68 crore in 2026 (Aavishkaar Capital); current stage label not confirmed.",
        "description": "Voice-first generative AI platform that helps businesses automate customer conversations across voice, chat and messaging.",
        "tags": ["speech", "nlp", "llm", "ml"], "verification": "verified", "last_checked": CHECKED,
        "sources": [
            src("https://india.entrepreneur.com/?p=94925", "Gnani.ai raises INR 68 Cr led by Aavishkaar Capital", "Entrepreneur India", "Founders, founded 2016, product description"),
            src("https://inc42.com/company/gnani-ai/", "Gnani.ai company profile", "Inc42", "Bengaluru, enterprise tech, founders"),
            src("https://www.gnani.ai/authors/ganesh-gopalan", "Ganesh Gopalan", "Gnani.ai (official)", "Co-founder and CEO"),
        ],
        "founders": [
            F("Ganesh Gopalan", "Co-founder & CEO", verification="verified",
              experience=["Technology leadership roles at Texas Instruments and IBM"],
              sources=[
                  src("https://www.gnani.ai/authors/ganesh-gopalan", "Ganesh Gopalan", "Gnani.ai (official)", "Co-founder and CEO; started Gnani in 2016"),
                  src("https://www.electronicsforu.com/?p=55772", "Gnani.ai profile", "Electronics For You", "Prior experience at Texas Instruments and IBM"),
              ]),
            F("Ananth Nagaraj", "Co-founder", verification="verified",
              experience=["Signal processing engineer at Aricent", "Led signal processing teams at Texas Instruments and Kyocera"],
              sources=[
                  src("https://yourstory.com/2020/01/techie-tuesday-ananth-nagaraj-gnani-speech-recognition", "Techie Tuesday: Ananth Nagaraj", "YourStory", "Co-founder; career before Gnani.ai"),
                  src("https://www.electronicsforu.com/?p=55772", "Gnani.ai profile", "Electronics For You", "Texas Instruments and Kyocera experience"),
                  src("https://inc42.com/company/gnani-ai/people/", "Gnani.ai people", "Inc42", "Listed as founder"),
              ]),
        ],
    },
    {
        "name": "Razorpay", "website": "https://razorpay.com", "domain": "FinTech", "location": "Bengaluru",
        "stage": None, "stage_note": "No funding stage confirmed from the sources checked.",
        "description": "Payments and financial services platform for Indian businesses, from startups to large merchants.",
        "tags": ["payments", "api"], "verification": "verified", "last_checked": CHECKED,
        "sources": [
            src("https://hackernoon.com/company/razorpay/about", "Razorpay company page", "HackerNoon", "Founded 2014, founders and roles, Bangalore headquarters"),
            src("https://ycombinator.com/companies/razorpay", "Razorpay", "Y Combinator", "Online payments for Indian startups and SMEs"),
            src("https://www.ey.com/en_in/entrepreneur-of-the-year/winners-2021/harshil-mathur-and-shashank-kumar", "Harshil Mathur and Shashank Kumar", "EY Entrepreneur of the Year", "Founders"),
        ],
        "founders": [
            F("Harshil Mathur", "Co-founder & CEO", verification="verified", education=["B.Tech, IIT Roorkee"],
              sources=[
                  src("https://hackernoon.com/company/razorpay/about", "Razorpay company page", "HackerNoon", "CEO & co-founder"),
                  src("https://www.startuptalky.com/razorpay-online-payment-services/", "Razorpay success story", "StartupTalky", "IIT Roorkee alumnus, B.Tech"),
                  src("https://www.ey.com/en_in/entrepreneur-of-the-year/winners-2021/harshil-mathur-and-shashank-kumar", "Harshil Mathur and Shashank Kumar", "EY", "Co-founder"),
              ]),
            F("Shashank Kumar", "Co-founder & CTO", verification="verified", education=["IIT Roorkee (alumnus)"],
              sources=[
                  src("https://hackernoon.com/company/razorpay/about", "Razorpay company page", "HackerNoon", "CTO & co-founder"),
                  src("https://www.startuptalky.com/razorpay-online-payment-services/", "Razorpay success story", "StartupTalky", "IIT Roorkee alumnus"),
              ]),
        ],
    },
    {
        "name": "Postman", "website": "https://www.postman.com", "domain": "Developer Tools", "location": "Bengaluru",
        "stage": None, "stage_note": "Raised multiple rounds; current stage label not confirmed.",
        "notes": "Founded in Bengaluru; more recent coverage describes the company as San Francisco-based.",
        "description": "API platform for building, testing and collaborating on APIs.",
        "tags": ["api", "testing"], "verification": "verified", "last_checked": CHECKED,
        "sources": [
            src("https://inc42.com/flash-feed/postman-7-mn-series-a/", "Postman raises $7 Mn Series A", "Inc42", "Founded 2014, headquartered in Bengaluru, founders"),
            src("https://business-standard.com/article/companies/software-startup-postman-s-valuation-tops-5-6-bn-after-225-mn-fundraise-121081801114_1.html", "Postman valuation tops $5.6 bn", "Business Standard", "Founded in 2014 by the three founders"),
            src("https://www.insightpartners.com/ideas/how-a-childhood-spent-coding-inspired-postman-founder-abhinav-asthana-to-revolutionize-the-developer-experience/", "Abhinav Asthana profile", "Insight Partners", "CEO, CTO and CPO roles"),
        ],
        "founders": [
            F("Abhinav Asthana", "Co-founder & CEO", verification="verified",
              experience=["Co-founded TeliportMe before Postman", "Software intern at Yahoo, Bangalore (2009)"],
              sources=[
                  src("https://www.insightpartners.com/ideas/how-a-childhood-spent-coding-inspired-postman-founder-abhinav-asthana-to-revolutionize-the-developer-experience/", "Abhinav Asthana profile", "Insight Partners", "CEO; Yahoo internship"),
                  src("https://yourstory.com/2016/06/postman", "How Postman went from a hobby to a platform", "YourStory", "Earlier startup TeliportMe"),
              ]),
            F("Ankit Sobti", "Co-founder & CTO", verification="verified",
              experience=["Product Manager at Media.net", "Met Asthana during an internship at Yahoo"],
              linkedin_url="https://www.linkedin.com/in/ankit-sobti/",
              sources=[
                  src("https://yourstory.com/2016/06/postman", "How Postman went from a hobby to a platform", "YourStory", "Co-founder and CTO"),
                  src("https://medium.com/the-spectrum/breakout-startup-15-postman-1d2b47073401", "Breakout Startup #15: Postman", "Medium (The Spectrum)", "Previously Product Manager at Media.net"),
                  src("https://review.firstround.com/podcast/from-chrome-extension-to-5b-platform-postmans-journey-abhinav-asthana-co-founder-ceo/", "Postman's journey", "First Round Review", "LinkedIn profile link (listed in the page's references; not opened by us)"),
              ]),
            F("Abhijit Kane", "Co-founder & CPO", verification="verified",
              experience=["Engineer at Walmart Labs before Postman", "Intern at TeliportMe"],
              linkedin_url="https://www.linkedin.com/in/abhijitkane/",
              sources=[
                  src("https://www.insightpartners.com/ideas/how-a-childhood-spent-coding-inspired-postman-founder-abhinav-asthana-to-revolutionize-the-developer-experience/", "Abhinav Asthana profile", "Insight Partners", "Co-founder and CPO"),
                  src("https://yourstory.com/2016/06/postman", "How Postman went from a hobby to a platform", "YourStory", "Walmart Labs; TeliportMe internship"),
                  src("https://review.firstround.com/podcast/from-chrome-extension-to-5b-platform-postmans-journey-abhinav-asthana-co-founder-ceo/", "Postman's journey", "First Round Review", "LinkedIn profile link (listed in the page's references; not opened by us)"),
              ]),
        ],
    },
]

UNVERIFIED = [
    U("Zerodha", "https://zerodha.com", "FinTech", "Bengaluru", "Stock broking and investing platform.", ["trading", "analytics"], [("Nithin Kamath", "Founder & CEO"), ("Nikhil Kamath", "Co-founder")]),
    U("Groww", "https://groww.in", "FinTech", "Bengaluru", "Investing platform for stocks and mutual funds.", ["trading", "payments"], [("Lalit Keshre", "Co-founder & CEO"), ("Harsh Jain", "Co-founder"), ("Neeraj Singh", "Co-founder"), ("Ishan Bansal", "Co-founder")]),
    U("CRED", "https://cred.club", "FinTech", "Bengaluru", "Credit card bill payments and rewards app.", ["payments"], [("Kunal Shah", "Founder & CEO")]),
    U("Cashfree Payments", "https://www.cashfree.com", "FinTech", "Bengaluru", "Payment gateway and payouts APIs for businesses.", ["payments", "api"], [("Akash Sinha", "Co-founder & CEO"), ("Reeju Datta", "Co-founder")]),
    U("Physics Wallah", "https://www.pw.live", "EdTech", "Noida", "Online and offline test-preparation learning platform.", ["education"], [("Alakh Pandey", "Founder & CEO"), ("Prateek Maheshwari", "Co-founder")]),
    U("upGrad", "https://www.upgrad.com", "EdTech", "Mumbai", "Online higher education and upskilling programmes.", ["education"], [("Ronnie Screwvala", "Co-founder"), ("Mayank Kumar", "Co-founder & MD")]),
    U("Unacademy", "https://unacademy.com", "EdTech", "Bengaluru", "Online learning platform for exam preparation.", ["education"], [("Gaurav Munjal", "Co-founder & CEO"), ("Roman Saini", "Co-founder"), ("Hemesh Singh", "Co-founder")]),
    U("Scaler", "https://www.scaler.com", "EdTech", "Bengaluru", "Tech upskilling programmes for software engineers.", ["education", "backend"], [("Abhimanyu Saxena", "Co-founder"), ("Anshuman Singh", "Co-founder")]),
    U("Ather Energy", "https://www.atherenergy.com", "ClimateTech", "Bengaluru", "Electric scooters and charging infrastructure.", ["energy-mobility"], [("Tarun Mehta", "Co-founder & CEO"), ("Swapnil Jain", "Co-founder & CTO")]),
    U("Yulu", "https://www.yulu.bike", "ClimateTech", "Bengaluru", "Shared electric mobility for short urban trips.", ["energy-mobility"], [("Amit Gupta", "Co-founder & CEO")]),
    U("Chakr Innovation", "", "ClimateTech", "Delhi NCR", "Emission control technology for diesel generators.", ["energy-mobility"], [("Kushagra Srivastava", "Co-founder"), ("Arpit Dhupar", "Co-founder")]),
    U("Log9 Materials", "https://log9materials.com", "ClimateTech", "Bengaluru", "Advanced battery and energy storage technology.", ["energy-mobility"], [("Akshay Singhal", "Co-founder & CEO"), ("Kartik Hajela", "Co-founder")]),
    U("Hasura", "https://hasura.io", "Developer Tools", "Bengaluru", "Instant GraphQL and data access APIs over databases.", ["api", "databases", "backend"], [("Tanmai Gopal", "Co-founder & CEO"), ("Rajoshi Ghosh", "Co-founder")]),
    U("BrowserStack", "https://www.browserstack.com", "Developer Tools", "Mumbai", "Cloud platform for testing websites and mobile apps.", ["testing", "devops-cloud"], [("Ritesh Arora", "Co-founder & CEO"), ("Nakul Aggarwal", "Co-founder & CTO")]),
    U("Practo", "https://www.practo.com", "HealthTech", "Bengaluru", "Doctor discovery, appointments and healthcare services.", ["healthcare"], [("Shashank ND", "Founder & CEO"), ("Abhinav Lal", "Co-founder")]),
    U("HealthifyMe", "https://www.healthifyme.com", "HealthTech", "Bengaluru", "Nutrition and fitness coaching app.", ["healthcare", "ml"], [("Tushar Vashisht", "Co-founder & CEO"), ("Sachin Shenoy", "Co-founder")]),
    U("Qure.ai", "https://qure.ai", "HealthTech", "Mumbai", "AI that reads medical scans such as X-rays and CT scans.", ["healthcare", "ml", "computer-vision"], [("Prashant Warier", "Co-founder & CEO"), ("Pooja Rao", "Co-founder")]),
    U("Wysa", "https://www.wysa.com", "HealthTech", "Bengaluru", "AI-assisted mental health support app.", ["healthcare", "nlp"], [("Jo Aggarwal", "Co-founder & CEO"), ("Ramakant Vempati", "Co-founder")]),
    U("Dozee", "", "HealthTech", "Bengaluru", "Contactless patient monitoring using sensors and AI.", ["healthcare", "ml"], [("Mudit Dandwate", "Co-founder & CEO"), ("Gaurav Parchani", "Co-founder")]),
    U("Ultrahuman", "https://www.ultrahuman.com", "HealthTech", "Bengaluru", "Wearables for health and metabolic tracking.", ["healthcare", "analytics"], [("Mohit Kumar", "Co-founder & CEO"), ("Vatsal Singhal", "Co-founder")]),
    U("Yellow.ai", "https://yellow.ai", "AI/ML", "Bengaluru", "Conversational AI agents for customer and employee support.", ["nlp", "llm", "ml", "crm-marketing"], [("Raghu Ravinutala", "Co-founder & CEO")]),
    U("Haptik", "https://www.haptik.ai", "AI/ML", "Mumbai", "Conversational AI platform for customer support.", ["nlp", "llm", "ml"], [("Aakrit Vaish", "Co-founder"), ("Swapan Rajdev", "Co-founder")]),
    U("Darwinbox", "https://darwinbox.com", "Enterprise Tech", "Hyderabad", "Cloud HR software for large organisations.", ["analytics", "backend"], [("Chaitanya Peddi", "Co-founder & CEO"), ("Jayant Paleti", "Co-founder"), ("Rohit Chennamaneni", "Co-founder")]),
    U("MoEngage", "https://www.moengage.com", "SaaS", "Bengaluru", "Customer engagement platform for marketing teams.", ["crm-marketing", "analytics", "data-engineering"], [("Raviteja Dodda", "Co-founder & CEO"), ("Yashwanth Kumar", "Co-founder")]),
    U("Whatfix", "https://whatfix.com", "Enterprise Tech", "Bengaluru", "Digital adoption platform with in-app guidance.", ["analytics", "frontend"], [("Khadim Batti", "Co-founder & CEO"), ("Vara Kumar Namburu", "Co-founder & CTO")]),
    U("Chargebee", "https://www.chargebee.com", "SaaS", "Chennai", "Subscription billing and revenue management software.", ["payments", "api", "backend"], [("Krish Subramanian", "Co-founder & CEO")]),
    U("Sprinto", "https://sprinto.com", "SaaS", "Bengaluru", "Compliance automation for security frameworks.", ["security-compliance"], [("Girish Redekar", "Co-founder & CEO"), ("Raghuveer Kancherla", "Co-founder")]),
]

STARTUPS = VERIFIED + UNVERIFIED
