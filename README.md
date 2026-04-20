# 📚 AI Book Generator

A production-grade AI-powered platform for generating high-quality, print-ready books for Amazon KDP. This system uses a sophisticated **Human-in-the-Loop** pipeline to ensure consistency, quality, and professional formatting.

## 🚀 Key Features

- **Multi-Chapter AI Pipeline**: Generates books with up to 50+ chapters while maintaining plot continuity using memory-aware summaries.
- **Professional PDF Engine**: 
  - Automatic **Table of Contents** generation.
  - Justified text with proper book indents.
  - Smart Markdown parsing for headings and sub-headings.
  - Professional Title Pages.
- **KDP-Ready formatting**: Optimized word counts (2,000+ words per chapter) and standard book layout conventions.
- **Interactive Dashboard**: Built with Streamlit for real-time progress tracking of generation, chapter review, and approval workflow.
- **Database Integration**: Powered by Supabase for reliable storage of outlines, chapters, and book metadata.

## 🛠️ Tech Stack

- **Large Language Model**: Llama 3.1 (via Groq API)
- **Frontend**: Streamlit
- **Backend/Worker**: Python Subprocess Pipeline
- **Database**: Supabase
- **PDF Generation**: ReportLab
- **Manuscript Export**: python-docx

## 📋 Installation

1. **Clone the repository**:
   ```bash
   git clone https://github.com/raheem0317/ai-book-generator.git
   cd ai-book-generator
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure Environment Variables**:
   Create a `.env` file in the root directory:
   ```env
   SUPABASE_URL=your_supabase_url
   SUPABASE_KEY=your_supabase_key
   AI_API_KEY=your_groq_api_key
   ```

4. **Run the Dashboard**:
   ```bash
   streamlit run src/dashboard.py
   ```

## 📖 How it Works

1. **Outline Phase**: Enter a book title and page count. The AI generates a structured outline with forced chapter counts.
2. **Generation Phase**: The background worker writes chapters sequentially. It uses the summaries of all previous chapters to ensure the story never loses track of the plot.
3. **Review Phase**: Approve, Reject, or provide feedback for each chapter.
4. **Final Export**: Download the final, typeset PDF or KDP-compliant DOCX.

## 📄 License

MIT License
