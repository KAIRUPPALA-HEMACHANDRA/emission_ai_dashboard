📌 Emissions AI Dashboard

An interactive emissions analytics platform that visualizes carbon emissions across different industries and sectors, combined with an AI-powered chat assistant for deeper exploration and insights.

This dashboard helps users understand emission patterns using both:

The uploaded emissions dataset

Live information from the internet (AI summarization + web search)

🚀 Features
📊 Interactive Emissions Dashboard


Visualizes emissions by sector, industry, and year

Line chart for emission trends

Bar charts for sector-wise and industry-wise emissions

Filters for year, country, and sector

💬 AI Chat Assistant

Two intelligent chat modes:

| Mode                  | Purpose                                                                  |
| --------------------- | ------------------------------------------------------------------------ |
| **Dashboard Data**    | Ask questions about the dataset (totals, trends, highest emitters, etc.) |
| **Internet Insights** | Searches the internet and provides summarized climate-related answers    |


Example queries:

Which sector has the highest emissions?

What is the trend of emissions over the years?

Which countries have committed to net-zero targets?

How can the steel industry reduce emissions?

🌍 Internet Intelligence

Uses:

Tavily Search API → fetch relevant online sources

OpenRouter AI → summarize findings into clean, structured insights

🧭 User-Centric Design

Clear UI layout (dashboard left, chat right)

“Clear chat” option to reset conversation

“About” section to guide users

🏗️ Tech Stack used

| Layer             | Technology                     |
| ----------------- | ------------------------------ |
| UI / Web App      | Streamlit                      |
| Data              | CSV dataset (pandas)           |
| AI – Internet Q&A | Tavily Search API + OpenRouter |
| Visualization     | Streamlit charts               |
| Language          | Python                         |


📁Folder structure:


emissions_dashboard/
│
├── app.py
├── requirements.txt
├── README.md
└── data/
    └── emissions.csv


🔧 Local Setup

1️⃣ Clone the repository
git clone <https://github.com/KAIRUPPALA-HEMACHANDRA/emission_ai_dashboard.git>

cd emissions_ai_dashboard

2️⃣ Create a virtual environment (optional but recommended)
python -m venv venv
venv\Scripts\activate   # Windows

3️⃣ Install dependencies
pip install -r requirements.txt

4️⃣ Configure API keys
Create environment variables:

setx TAVILY_API_KEY "your-tavily-key"
setx OPENROUTER_API_KEY "your-openrouter-key"

Restart the terminal after running these.

5️⃣ Run the app
streamlit run app.py



🌐 Deployment (Render)
1️⃣ Push the project to GitHub

Include:
app.py
requirements.txt
README.md
data/emissions.csv

2️⃣ On Render
Go to https://dashboard.render.com
New → Web Service
Select your GitHub repository

Set:
| Field | Value |
|-------|--------|
| Environment | Python |
| Build command | pip install -r requirements.txt |
| Start command | streamlit run app.py --server.port $PORT --server.address 0.0.0.0 |

3️⃣ Add environment variables
In Render → Environment:

TAVILY_API_KEY = your-tavily-key
OPENROUTER_API_KEY = your-openrouter-key

4️⃣ Deploy
Render will build & launch the app.
The public URL will look like:

https://emission-ai-dashboard.onrender.com/



👨‍💻 Author

Hemachandra Kairuppala

