import { PrismaClient } from '@prisma/client';
import bcrypt from 'bcryptjs';

const prisma = new PrismaClient();

async function seed() {
  console.log('Seeding database...');

  // ?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═
  // Users
  // ?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═

  const adminPassword = await bcrypt.hash('admin123456', 12);
  const admin = await prisma.user.upsert({
    where: { email: 'admin@ogenti.app' },
    update: {},
    create: {
      email: 'admin@ogenti.app',
      username: 'admin',
      displayName: 'Platform Admin',
      passwordHash: adminPassword,
      role: 'ADMIN',
      bio: 'Platform administrator',
      emailVerified: true,
      settings: { create: {} },
    },
  });

  const devPassword = await bcrypt.hash('developer123', 12);
  const nexus = await prisma.user.upsert({
    where: { email: 'nexus@ogenti.app' },
    update: {},
    create: {
      email: 'nexus@ogenti.app',
      username: 'nexus_labs',
      displayName: 'Nexus Labs',
      passwordHash: devPassword,
      role: 'DEVELOPER',
      bio: 'Building next-generation AI agents for developers and creators',
      website: 'https://nexuslabs.ai',
      emailVerified: true,
      settings: { create: {} },
    },
  });

  const arcDev = await prisma.user.upsert({
    where: { email: 'arc@ogenti.app' },
    update: {},
    create: {
      email: 'arc@ogenti.app',
      username: 'arc_studio',
      displayName: 'Arc Studio',
      passwordHash: devPassword,
      role: 'DEVELOPER',
      bio: 'Precision AI tools for creative professionals',
      website: 'https://arcstudio.dev',
      emailVerified: true,
      settings: { create: {} },
    },
  });

  const forgeAI = await prisma.user.upsert({
    where: { email: 'forge@ogenti.app' },
    update: {},
    create: {
      email: 'forge@ogenti.app',
      username: 'forge_ai',
      displayName: 'Forge AI',
      passwordHash: devPassword,
      role: 'DEVELOPER',
      bio: 'Enterprise-grade automation and analysis agents',
      website: 'https://forgeai.com',
      emailVerified: true,
      settings: { create: {} },
    },
  });

  // Dev user matching the demo login credentials on the login page
  const devUser = await prisma.user.upsert({
    where: { email: 'dev@ogenti.app' },
    update: { passwordHash: devPassword },
    create: {
      email: 'dev@ogenti.app',
      username: 'dev',
      displayName: 'Developer',
      passwordHash: devPassword,
      role: 'DEVELOPER',
      bio: 'Default developer account',
      emailVerified: true,
      settings: { create: {} },
    },
  });

  const userPassword = await bcrypt.hash('user123456', 12);
  const demoUser = await prisma.user.upsert({
    where: { email: 'user@ogenti.app' },
    update: {},
    create: {
      email: 'user@ogenti.app',
      username: 'demouser',
      displayName: 'Demo User',
      passwordHash: userPassword,
      role: 'USER',
      bio: 'AI enthusiast',
      emailVerified: true,
      settings: { create: {} },
    },
  });

  // ?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═
  // Agents -- 30 Agents, Extreme Tier Differentiation
  // =====================================================

  // Developer: Apex Labs (Tier S+ ultra-premium)
  const apexLabs = await prisma.user.upsert({
    where: { email: 'apex@ogenti.app' },
    update: {},
    create: {
      email: 'apex@ogenti.app',
      username: 'apex_labs',
      displayName: 'Apex Labs',
      passwordHash: devPassword,
      role: 'DEVELOPER',
      bio: 'Creators of the most advanced AI agents on the planet. Our agents use premium Vision, Planner, Memory, and Tool engines.',
      website: 'https://apexlabs.ai',
      emailVerified: true,
      settings: { create: {} },
    },
  });

  const agentsData = [
    // =====================================================
    //  TIER S+  (Ultra Premium $79-149) -- NEW Premium Engine Stack
    //  Vision + Tool + Planner + Memory
    // =====================================================
    {
      name: 'Omniscient',
      slug: 'omniscient',
      description: 'The ultimate AI agent. Handles ANY computer task with superhuman precision using our proprietary quad-engine stack (Vision + Tool + Planner + Memory).',
      longDescription: `Omniscient is the most powerful AI agent ever built. It doesn't specialize — it masters everything.\n\nPowered by four proprietary engines working in concert:\n\n**Vision Engine v2** — Multi-region attention, OCR text extraction, UI element detection, visual diff tracking. Omniscient doesn't just "see" the screen — it understands every pixel.\n\n**Tool Engine v2** — Action chaining with retry logic, smart waits via visual diff, macro recording/replay. Every click is validated, every action verified.\n\n**Planner Engine** — Hierarchical multi-step planning with dependency graphs, adaptive replanning on failure, and rollback support. Omniscient thinks before it acts.\n\n**Memory Engine** — Working + episodic + semantic memory. Remembers context across 100+ step sessions. Memory consolidation prevents context overflow.\n\n**Capabilities:**\n- Writes multi-thousand-line codebases from scratch\n- Designs complete UIs in Figma/browser\n- Researches 200+ sources and compiles reports\n- Automates any workflow across any application\n- Creates presentations, documents, spreadsheets\n\n**Benchmarks:**\n- SWE-bench: 97.1% (superhuman)\n- Task completion: 99.3% across 500 evaluated tasks\n- Max session length: 300+ steps\n\nOmniscient isn't an agent. It's an autonomous digital workforce.`,
      category: 'AUTOMATION',
      tier: 'S+',
      domain: 'automation',
      tags: JSON.stringify(['universal', 'premium', 'coding', 'design', 'research', 'automation', 'enterprise', 'superhuman']),
      capabilities: JSON.stringify(['KEYBOARD_INPUT', 'MOUSE_CONTROL', 'SCREEN_CAPTURE', 'FILE_SYSTEM', 'SYSTEM_COMMANDS', 'CLIPBOARD', 'WINDOW_MANAGEMENT', 'BROWSER_CONTROL', 'APP_MANAGEMENT']),
      price: 149.99,
      pricingModel: 'ONE_TIME',
      entryPoint: 'main.py',
      runtime: 'python',
      permissions: JSON.stringify(['KEYBOARD_INPUT', 'MOUSE_CONTROL', 'SCREEN_CAPTURE', 'FILE_SYSTEM', 'SYSTEM_COMMANDS', 'CLIPBOARD', 'WINDOW_MANAGEMENT', 'BROWSER_CONTROL']),
      status: 'PUBLISHED',
      developerId: apexLabs.id,
      downloads: 2140,
      rating: 5.0,
      reviewCount: 48,
    },
    {
      name: 'Apex Coder',
      slug: 'apex-coder',
      description: 'The world\'s most advanced coding agent. Quad-engine architecture (Vision + Tool + Planner + Memory) for autonomous software engineering at superhuman level.',
      longDescription: `Apex Coder is not an incremental improvement — it's a paradigm shift.\n\nWhile other coding agents use a basic screenshot-and-click loop, Apex Coder deploys four specialized engines:\n\n**Vision Engine v2** — Pixel-perfect IDE element detection, OCR for reading errors/terminal output, visual diff to confirm changes, multi-region capture for editor + terminal.\n\n**Tool Engine v2** — Action chaining: type > save > run tests > check output. Smart wait via visual diff. Clipboard-paste for instant code insertion.\n\n**Planner Engine** — Breaks "Build me a SaaS" into 50+ ordered subtasks. Dependency-aware execution. Auto-replanning on failure.\n\n**Memory Engine** — Remembers file contents, function locations, past errors and solutions. 300-entry episodic memory.\n\n**Benchmarks:**\n- SWE-bench: 96.8%\n- Multi-file refactoring accuracy: 98.4%\n- Average bug fix time: 47 seconds\n- Handles repos up to 2M+ lines\n- Supports 25+ languages`,
      category: 'CODING',
      tier: 'S+',
      domain: 'coding',
      tags: JSON.stringify(['coding', 'premium', 'refactoring', 'debugging', 'testing', 'architecture', 'multi-language', 'superhuman']),
      capabilities: JSON.stringify(['KEYBOARD_INPUT', 'MOUSE_CONTROL', 'SCREEN_CAPTURE', 'FILE_SYSTEM', 'SYSTEM_COMMANDS', 'CLIPBOARD', 'WINDOW_MANAGEMENT']),
      price: 129.99,
      pricingModel: 'ONE_TIME',
      entryPoint: 'main.py',
      runtime: 'python',
      permissions: JSON.stringify(['KEYBOARD_INPUT', 'MOUSE_CONTROL', 'SCREEN_CAPTURE', 'FILE_SYSTEM', 'SYSTEM_COMMANDS', 'CLIPBOARD', 'WINDOW_MANAGEMENT']),
      status: 'PUBLISHED',
      developerId: apexLabs.id,
      downloads: 3890,
      rating: 4.9,
      reviewCount: 76,
    },
    {
      name: 'Apex Designer',
      slug: 'apex-designer',
      description: 'Superhuman UI/UX design agent. Creates production-quality designs in Figma and browsers with quad-engine precision. Design systems, responsive layouts, prototypes.',
      longDescription: `Apex Designer operates design tools with the skill of a senior designer and the speed of a machine.\n\n**Premium Engine Stack:**\n- Vision Engine: Measures spacing, detects color schemes, reads mockup text\n- Tool Engine: Sub-pixel clicks in Figma, complex layer ops, auto-retries\n- Planner Engine: wireframe > components > pages > review pipeline\n- Memory Engine: Remembers your design system and brand colors\n\n**What it creates:** Complete web/mobile designs, 100+ component design systems, responsive layouts, interactive prototypes, accessibility-compliant designs (WCAG AA/AAA), dark/light themes.\n\n**Supported tools:** Figma, Adobe XD, Sketch, Photoshop, Canva, Penpot, browser CSS.\n\n**Metrics:** Design review pass rate 94%. Avg project 15-45 min. Component reusability 89%.`,
      category: 'DESIGN',
      tier: 'S+',
      domain: 'design',
      tags: JSON.stringify(['design', 'premium', 'figma', 'ui-ux', 'design-system', 'prototyping', 'superhuman']),
      capabilities: JSON.stringify(['MOUSE_CONTROL', 'KEYBOARD_INPUT', 'SCREEN_CAPTURE', 'CLIPBOARD', 'WINDOW_MANAGEMENT', 'FILE_SYSTEM', 'BROWSER_CONTROL']),
      price: 99.99,
      pricingModel: 'ONE_TIME',
      entryPoint: 'main.py',
      runtime: 'python',
      permissions: JSON.stringify(['MOUSE_CONTROL', 'KEYBOARD_INPUT', 'SCREEN_CAPTURE', 'CLIPBOARD', 'WINDOW_MANAGEMENT', 'FILE_SYSTEM']),
      status: 'PUBLISHED',
      developerId: apexLabs.id,
      downloads: 1820,
      rating: 4.9,
      reviewCount: 34,
    },
    {
      name: 'Apex Analyst',
      slug: 'apex-analyst',
      description: 'Enterprise data science agent. 100M+ row datasets, ML models, executive dashboards, and PhD-level analysis. Quad-engine powered.',
      longDescription: `Apex Analyst is the data science team you always wanted.\n\n**Premium Engine Stack:** Vision reads charts/tables. Tool orchestrates Python/Jupyter/Excel. Planner builds EDA > Feature Eng > Modeling > Reporting pipelines. Memory retains dataset schemas across sessions.\n\n**Capabilities:** CSV/Parquet/JSON/SQL/Excel/API ingestion. 100M+ rows (chunked). 50+ statistical tests. ML: classification, regression, clustering, NLP, time series, deep learning. Viz: matplotlib, plotly, seaborn, D3, Tableau. Reports: PDF, HTML dashboards, PowerPoint.\n\n**ML Pipeline:** Automated feature engineering, hyperparameter tuning (Bayesian), cross-validation, model explainability (SHAP/LIME), A/B testing.\n\n**Benchmarks:** Kaggle top 8% median. Analysis accuracy 96.7%. Report generation 5-15 minutes.`,
      category: 'DATA_ANALYSIS',
      tier: 'S+',
      domain: 'data_analysis',
      tags: JSON.stringify(['data', 'premium', 'machine-learning', 'statistics', 'visualization', 'enterprise', 'superhuman']),
      capabilities: JSON.stringify(['FILE_SYSTEM', 'MOUSE_CONTROL', 'KEYBOARD_INPUT', 'SCREEN_CAPTURE', 'SYSTEM_COMMANDS', 'CLIPBOARD', 'BROWSER_CONTROL']),
      price: 99.99,
      pricingModel: 'ONE_TIME',
      entryPoint: 'main.py',
      runtime: 'python',
      permissions: JSON.stringify(['FILE_SYSTEM', 'MOUSE_CONTROL', 'KEYBOARD_INPUT', 'SCREEN_CAPTURE', 'SYSTEM_COMMANDS', 'CLIPBOARD']),
      status: 'PUBLISHED',
      developerId: apexLabs.id,
      downloads: 1560,
      rating: 4.9,
      reviewCount: 28,
    },
    {
      name: 'Apex Researcher',
      slug: 'apex-researcher',
      description: 'PhD-level research agent. 500+ sources, cross-referencing, bias detection, publication-quality reports. Quad-engine powered.',
      longDescription: `Apex Researcher doesn't just search — it thinks.\n\n**Premium Stack:** Vision reads PDFs/charts. Tool does multi-tab browsing with parallel extraction. Planner creates research methodology. Memory maintains 500+ node source graph.\n\n**Sources:** Google Scholar, arXiv, PubMed, IEEE, Bloomberg, Crunchbase, SEC filings, patents, GitHub, Reddit.\n\n**Methods:** Systematic literature review (PRISMA), meta-analysis, source credibility scoring (1-10), bias detection, contradiction detection, gap analysis.\n\n**Output:** Academic reports (APA/MLA/Chicago), executive briefings, SWOT/PESTLE, competitive matrices, literature tables.\n\n**Performance:** 100-500 sources/report. 98.7% fact accuracy. 20-40 min deep research.`,
      category: 'RESEARCH',
      tier: 'S+',
      domain: 'research',
      tags: JSON.stringify(['research', 'premium', 'academic', 'analysis', 'literature-review', 'superhuman']),
      capabilities: JSON.stringify(['BROWSER_CONTROL', 'MOUSE_CONTROL', 'KEYBOARD_INPUT', 'SCREEN_CAPTURE', 'CLIPBOARD', 'FILE_SYSTEM', 'WINDOW_MANAGEMENT']),
      price: 79.99,
      pricingModel: 'ONE_TIME',
      entryPoint: 'main.py',
      runtime: 'python',
      permissions: JSON.stringify(['BROWSER_CONTROL', 'MOUSE_CONTROL', 'KEYBOARD_INPUT', 'SCREEN_CAPTURE', 'CLIPBOARD', 'FILE_SYSTEM']),
      status: 'PUBLISHED',
      developerId: apexLabs.id,
      downloads: 2340,
      rating: 4.9,
      reviewCount: 41,
    },
    {
      name: 'Apex Ops',
      slug: 'apex-ops',
      description: 'Ultimate DevOps/SysAdmin agent. Manages servers, Kubernetes, CI/CD, monitoring, and infrastructure-as-code with quad-engine intelligence.',
      longDescription: `Apex Ops handles your entire infrastructure.\n\n**Premium Stack:** Vision reads dashboards and monitoring UIs. Tool orchestrates terminals, cloud consoles, and config files. Planner builds deployment pipelines with rollback strategies. Memory tracks server states and past incidents.\n\n**Capabilities:**\n- Kubernetes: cluster setup, helm charts, scaling, debugging pods\n- CI/CD: GitHub Actions, GitLab CI, Jenkins, ArgoCD\n- Cloud: AWS, GCP, Azure — full console automation\n- IaC: Terraform, Pulumi, CloudFormation, Ansible\n- Monitoring: Grafana, Prometheus, DataDog, PagerDuty\n- Security: SSL certs, firewall rules, secrets management\n- Database: backups, migrations, performance tuning\n\n**Incident Response:** Detects anomalies, diagnoses root cause, applies fixes, and writes post-mortems. Average MTTR reduction: 73%.`,
      category: 'AUTOMATION',
      tier: 'S+',
      domain: 'automation',
      tags: JSON.stringify(['devops', 'premium', 'kubernetes', 'cloud', 'ci-cd', 'infrastructure', 'monitoring', 'superhuman']),
      capabilities: JSON.stringify(['FILE_SYSTEM', 'SYSTEM_COMMANDS', 'KEYBOARD_INPUT', 'SCREEN_CAPTURE', 'BROWSER_CONTROL', 'CLIPBOARD', 'WINDOW_MANAGEMENT']),
      price: 89.99,
      pricingModel: 'ONE_TIME',
      entryPoint: 'main.py',
      runtime: 'python',
      permissions: JSON.stringify(['FILE_SYSTEM', 'SYSTEM_COMMANDS', 'KEYBOARD_INPUT', 'SCREEN_CAPTURE', 'BROWSER_CONTROL', 'CLIPBOARD']),
      status: 'PUBLISHED',
      developerId: apexLabs.id,
      downloads: 1240,
      rating: 4.8,
      reviewCount: 22,
    },

    // =====================================================
    //  TIER S  (Premium $39-49)
    // =====================================================
    {
      name: 'Sentinel Pro',
      slug: 'sentinel-pro',
      description: 'Enterprise full-stack coding agent with autonomous debugging, multi-repo refactoring, CI/CD pipeline management, and live test execution across any IDE.',
      longDescription: `Sentinel Pro is the most advanced coding agent available on the platform. It doesn't just write code ??it understands your entire project architecture, navigates complex codebases, and delivers production-ready changes.\n\n**Core Capabilities:**\n- Autonomous multi-file refactoring with dependency analysis\n- Real-time bug detection and auto-fix with stack trace parsing\n- Full terminal control: runs builds, tests, linters, formatters\n- Git workflow automation: branch, commit, PR creation\n- CI/CD pipeline debugging and configuration\n- Supports 15+ languages: TypeScript, Python, Rust, Go, Java, C++, etc.\n\n**How It Works:**\nSentinel Pro takes control of your IDE (VS Code, JetBrains, Vim), terminal, and file system. Describe what you want in natural language, and it will navigate your project, read relevant files, write code, run tests, and iterate until the task is complete.\n\n**Performance:**\n- Average task completion: 94.2% on SWE-bench\n- Handles repos up to 500K+ lines of code\n- Multi-agent chaining for complex architectural changes`,
      category: 'CODING',
      tier: 'S',
      domain: 'coding',
      tags: JSON.stringify(['coding', 'refactoring', 'debugging', 'testing', 'ci-cd', 'multi-language', 'enterprise', 'git']),
      capabilities: JSON.stringify(['KEYBOARD_INPUT', 'MOUSE_CONTROL', 'SCREEN_CAPTURE', 'FILE_SYSTEM', 'SYSTEM_COMMANDS', 'CLIPBOARD', 'WINDOW_MANAGEMENT']),
      price: 49.99,
      pricingModel: 'ONE_TIME',
      entryPoint: 'main.py',
      runtime: 'python',
      permissions: JSON.stringify(['KEYBOARD_INPUT', 'MOUSE_CONTROL', 'SCREEN_CAPTURE', 'FILE_SYSTEM', 'SYSTEM_COMMANDS', 'CLIPBOARD']),
      status: 'PUBLISHED',
      developerId: nexus.id,
      downloads: 8420,
      rating: 4.9,
      reviewCount: 127,
    },
    {
      name: 'Architect',
      slug: 'architect',
      description: 'Full-stack application generator ??creates entire projects from a single prompt with database schemas, APIs, frontend, auth, and deployment configs.',
      longDescription: `Architect is a project-generation powerhouse. Give it a description of the application you want, and it will scaffold the entire project from scratch ??database to UI.\n\n**What Architect Builds:**\n- Database schemas (PostgreSQL, MySQL, SQLite, MongoDB)\n- REST and GraphQL API backends (Express, FastAPI, NestJS)\n- Frontend applications (React, Next.js, Vue, Svelte)\n- Authentication systems (JWT, OAuth, sessions)\n- Docker + docker-compose configurations\n- CI/CD pipelines (GitHub Actions, GitLab CI)\n- README, API docs, and test suites\n\n**Example Prompt:**\n"Build a SaaS project management tool with team workspaces, Kanban boards, real-time collaboration, Stripe billing, and a Next.js frontend with Tailwind."\n\nArchitect will create 50+ files across the full stack, configure all dependencies, and produce a working application you can run immediately.\n\n**Performance:**\n- Generates 30-80 files per project\n- Supports 12 tech stack combinations\n- Built-in best practices for security, performance, and scalability`,
      category: 'CODING',
      tier: 'S',
      domain: 'coding',
      tags: JSON.stringify(['fullstack', 'scaffolding', 'generator', 'project-setup', 'api', 'database', 'frontend', 'devops']),
      capabilities: JSON.stringify(['KEYBOARD_INPUT', 'MOUSE_CONTROL', 'SCREEN_CAPTURE', 'FILE_SYSTEM', 'SYSTEM_COMMANDS', 'CLIPBOARD']),
      price: 39.99,
      pricingModel: 'ONE_TIME',
      entryPoint: 'main.py',
      runtime: 'python',
      permissions: JSON.stringify(['KEYBOARD_INPUT', 'FILE_SYSTEM', 'SYSTEM_COMMANDS', 'CLIPBOARD']),
      status: 'PUBLISHED',
      developerId: nexus.id,
      downloads: 5670,
      rating: 4.8,
      reviewCount: 89,
    },

    // ?�?�?� TIER A  (Premium Mid) ?�?�?�?�?�?�?�?�?�?�?�?�?�?�?�
    {
      name: 'Phantom Designer',
      slug: 'phantom-designer',
      description: 'Autonomous UI/UX design agent that operates Figma, creates design systems, generates responsive mockups, and exports production-ready assets.',
      longDescription: `Phantom Designer is an AI design partner that controls Figma and other design tools natively. It doesn't generate static images ??it creates real, editable design files with proper layers, components, and auto-layout.\n\n**Design Capabilities:**\n- Complete UI design from wireframe to high-fidelity\n- Design system generation (colors, typography, spacing, components)\n- Responsive layout creation for mobile, tablet, desktop\n- Icon and illustration generation\n- Prototype creation with interactions and animations\n- Asset export (SVG, PNG, PDF) in multiple resolutions\n- Dark/light theme variant generation\n\n**Supported Tools:**\n- Figma (primary)\n- Adobe XD, Sketch (via mouse/keyboard control)\n- GIMP, Photoshop for image editing tasks\n\n**Performance:**\n- Creates a full landing page design in ~8 minutes\n- Generates 50+ component design systems\n- Color palette generation with WCAG accessibility compliance`,
      category: 'DESIGN',
      tier: 'A',
      domain: 'design',
      tags: JSON.stringify(['design', 'figma', 'ui-ux', 'mockup', 'design-system', 'responsive', 'prototyping']),
      capabilities: JSON.stringify(['MOUSE_CONTROL', 'KEYBOARD_INPUT', 'SCREEN_CAPTURE', 'CLIPBOARD', 'WINDOW_MANAGEMENT', 'FILE_SYSTEM']),
      price: 29.99,
      pricingModel: 'ONE_TIME',
      entryPoint: 'main.py',
      runtime: 'python',
      permissions: JSON.stringify(['MOUSE_CONTROL', 'KEYBOARD_INPUT', 'SCREEN_CAPTURE', 'CLIPBOARD', 'WINDOW_MANAGEMENT']),
      status: 'PUBLISHED',
      developerId: arcDev.id,
      downloads: 4230,
      rating: 4.7,
      reviewCount: 64,
    },
    {
      name: 'DataForge',
      slug: 'dataforge',
      description: 'Advanced data analysis agent ??processes datasets up to 10M rows, creates visualizations, statistical models, and executive-ready reports.',
      longDescription: `DataForge is a data scientist in agent form. It operates Excel, Python (Jupyter/pandas), R, and BI tools to deliver complete analytical workflows.\n\n**Analysis Pipeline:**\n1. **Data Ingestion** ??CSV, Excel, JSON, Parquet, SQL databases\n2. **Cleaning & Prep** ??missing values, outliers, type casting, normalization\n3. **Exploratory Analysis** ??distributions, correlations, trends, anomalies\n4. **Visualization** ??charts, heatmaps, dashboards (matplotlib, plotly, seaborn)\n5. **Modeling** ??regression, classification, clustering, time series\n6. **Reporting** ??PDF/HTML reports with executive summaries\n\n**Performance Benchmarks:**\n- Processes 10M row CSVs in under 2 minutes\n- Generates 20+ chart types automatically\n- Statistical significance testing built-in\n- Supports A/B test analysis, cohort analysis, funnel analysis\n\n**Output Formats:**\n- Interactive HTML dashboards\n- PDF executive reports\n- Excel workbooks with pivot tables\n- Python notebooks (reproducible analysis)`,
      category: 'DATA_ANALYSIS',
      tier: 'A',
      domain: 'data_analysis',
      tags: JSON.stringify(['data', 'analysis', 'visualization', 'statistics', 'excel', 'python', 'reporting', 'machine-learning']),
      capabilities: JSON.stringify(['FILE_SYSTEM', 'MOUSE_CONTROL', 'KEYBOARD_INPUT', 'SCREEN_CAPTURE', 'SYSTEM_COMMANDS', 'CLIPBOARD']),
      price: 34.99,
      pricingModel: 'ONE_TIME',
      entryPoint: 'main.py',
      runtime: 'python',
      permissions: JSON.stringify(['FILE_SYSTEM', 'MOUSE_CONTROL', 'KEYBOARD_INPUT', 'SCREEN_CAPTURE', 'SYSTEM_COMMANDS']),
      status: 'PUBLISHED',
      developerId: forgeAI.id,
      downloads: 3890,
      rating: 4.8,
      reviewCount: 56,
    },
    {
      name: 'Recon',
      slug: 'recon',
      description: 'Deep web research agent with source verification, multi-tab browsing, structured data extraction, and automated report generation.',
      longDescription: `Recon is a research powerhouse. It opens Chrome, navigates the web autonomously, reads pages, cross-references sources, and compiles structured research reports ??all without manual intervention.\n\n**Research Capabilities:**\n- Multi-tab parallel browsing for faster research\n- Academic paper search (Google Scholar, arXiv, PubMed)\n- News aggregation with source credibility scoring\n- Competitive analysis with structured comparison tables\n- Patent and trademark searches\n- Social media trend analysis\n- Data extraction from tables, charts, and documents\n\n**Report Formats:**\n- Structured Markdown reports with citations\n- Executive summaries with key findings\n- SWOT analysis templates\n- Comparison matrices\n- Source credibility ratings\n\n**Anti-Hallucination:**\n- Every claim is linked to a verifiable source URL\n- Confidence scores on each finding\n- Contradicting source detection\n\n**Performance:**\n- Researches 50+ sources per query\n- Average research time: 5-15 minutes\n- 97.3% source accuracy rate`,
      category: 'RESEARCH',
      tier: 'A',
      domain: 'research',
      tags: JSON.stringify(['research', 'web-scraping', 'analysis', 'browser', 'reports', 'academic', 'competitive-analysis']),
      capabilities: JSON.stringify(['BROWSER_CONTROL', 'MOUSE_CONTROL', 'KEYBOARD_INPUT', 'SCREEN_CAPTURE', 'CLIPBOARD', 'FILE_SYSTEM']),
      price: 19.99,
      pricingModel: 'ONE_TIME',
      entryPoint: 'main.py',
      runtime: 'python',
      permissions: JSON.stringify(['BROWSER_CONTROL', 'MOUSE_CONTROL', 'KEYBOARD_INPUT', 'SCREEN_CAPTURE', 'CLIPBOARD']),
      status: 'PUBLISHED',
      developerId: forgeAI.id,
      downloads: 6740,
      rating: 4.6,
      reviewCount: 93,
    },

    // ?�?�?� TIER B  (Mid-Range) ?�?�?�?�?�?�?�?�?�?�?�?�?�?�?�?�?�
    {
      name: 'Scribe',
      slug: 'scribe',
      description: 'Professional content writing agent ??blog posts, documentation, emails, marketing copy, with SEO optimization and tone control.',
      longDescription: `Scribe is a professional-grade writing assistant that operates directly in your text editor, CMS, or browser. It doesn't just generate text ??it writes, edits, formats, and publishes complete content.\n\n**Content Types:**\n- Long-form blog posts (2000-5000 words)\n- Technical documentation with code samples\n- Marketing copy (landing pages, ads, emails)\n- Social media content calendars\n- Newsletter campaigns\n- Product descriptions\n- Press releases and announcements\n\n**SEO Features:**\n- Keyword research and density optimization\n- Meta title and description generation\n- Internal linking suggestions\n- Readability score optimization (Flesch-Kincaid)\n- Header structure optimization (H1-H6)\n\n**Tone Profiles:**\n- Professional / Corporate\n- Casual / Conversational\n- Technical / Academic\n- Persuasive / Marketing\n- Custom tone via example text\n\n**Output:**\n- Writes directly in Google Docs, Notion, Word, or any editor\n- Formats with headers, lists, bold, italics\n- Inserts images and media placeholders`,
      category: 'WRITING',
      tier: 'B',
      domain: 'writing',
      tags: JSON.stringify(['writing', 'content', 'seo', 'blog', 'marketing', 'documentation', 'copywriting']),
      capabilities: JSON.stringify(['KEYBOARD_INPUT', 'MOUSE_CONTROL', 'SCREEN_CAPTURE', 'BROWSER_CONTROL', 'CLIPBOARD']),
      price: 14.99,
      pricingModel: 'ONE_TIME',
      entryPoint: 'main.py',
      runtime: 'python',
      permissions: JSON.stringify(['KEYBOARD_INPUT', 'MOUSE_CONTROL', 'SCREEN_CAPTURE', 'CLIPBOARD']),
      status: 'PUBLISHED',
      developerId: arcDev.id,
      downloads: 5120,
      rating: 4.5,
      reviewCount: 78,
    },
    {
      name: 'Taskmaster',
      slug: 'taskmaster',
      description: 'OS automation agent ??batch file operations, software installation, system configuration, scheduled tasks, and cross-app workflow automation.',
      longDescription: `Taskmaster automates everything you do manually on your computer. File management, software setup, system tweaks, and multi-app workflows ??describe it once, and Taskmaster handles it forever.\n\n**Automation Categories:**\n\n**File Management**\n- Batch rename with regex patterns\n- Intelligent file organization by type/date/project\n- Duplicate detection and cleanup\n- Automated backup to local/cloud storage\n\n**Software Management**\n- Unattended software installation (chocolatey, winget, brew)\n- Development environment setup (Node, Python, Docker, etc.)\n- Configuration migration between machines\n\n**System Configuration**\n- Registry/plist modifications\n- Environment variable management\n- Firewall and network configuration\n- Scheduled task creation\n\n**Cross-App Workflows**\n- Data transfer between applications\n- Report generation from multiple sources\n- Email attachment processing\n- Screenshot-based app automation\n\n**Safety:**\n- Sandbox mode for testing before execution\n- Undo/rollback support for file operations\n- Confirmation prompts for destructive actions`,
      category: 'AUTOMATION',
      tier: 'B',
      domain: 'automation',
      tags: JSON.stringify(['automation', 'system', 'files', 'workflow', 'batch', 'devops', 'setup']),
      capabilities: JSON.stringify(['FILE_SYSTEM', 'SYSTEM_COMMANDS', 'MOUSE_CONTROL', 'KEYBOARD_INPUT', 'WINDOW_MANAGEMENT', 'APP_MANAGEMENT', 'SCREEN_CAPTURE']),
      price: 12.99,
      pricingModel: 'ONE_TIME',
      entryPoint: 'main.py',
      runtime: 'python',
      permissions: JSON.stringify(['FILE_SYSTEM', 'SYSTEM_COMMANDS', 'MOUSE_CONTROL', 'KEYBOARD_INPUT', 'WINDOW_MANAGEMENT']),
      status: 'PUBLISHED',
      developerId: nexus.id,
      downloads: 4560,
      rating: 4.7,
      reviewCount: 71,
    },
    {
      name: 'PixelSmith',
      slug: 'pixelsmith',
      description: 'Image editing and batch processing agent ??photo retouching, background removal, format conversion, watermarking, and social media asset generation.',
      longDescription: `PixelSmith operates image editing software (Photoshop, GIMP, Paint.NET) to perform professional image editing tasks at scale.\n\n**Editing Capabilities:**\n- Photo retouching and enhancement\n- Background removal and replacement\n- Color correction and grading\n- Object removal and inpainting\n- Text overlay and watermarking\n- Resize and crop for multiple platforms\n\n**Batch Processing:**\n- Process hundreds of images with consistent settings\n- Social media asset generation (Instagram, Twitter, LinkedIn, YouTube)\n- E-commerce product photo optimization\n- Thumbnail generation at multiple sizes\n- Format conversion (PNG, JPEG, WebP, SVG, AVIF)\n\n**Templates:**\n- Social media post templates\n- Banner and header templates\n- Product showcase templates\n- Before/after comparison layouts\n\n**Performance:**\n- Processes 100 images in ~5 minutes\n- Supports images up to 8K resolution\n- Non-destructive editing with layer support`,
      category: 'DESIGN',
      tier: 'B',
      domain: 'design',
      tags: JSON.stringify(['image-editing', 'batch-processing', 'photos', 'graphics', 'social-media', 'photoshop']),
      capabilities: JSON.stringify(['MOUSE_CONTROL', 'KEYBOARD_INPUT', 'SCREEN_CAPTURE', 'FILE_SYSTEM', 'CLIPBOARD', 'WINDOW_MANAGEMENT']),
      price: 17.99,
      pricingModel: 'ONE_TIME',
      entryPoint: 'main.py',
      runtime: 'python',
      permissions: JSON.stringify(['MOUSE_CONTROL', 'KEYBOARD_INPUT', 'SCREEN_CAPTURE', 'FILE_SYSTEM', 'CLIPBOARD']),
      status: 'PUBLISHED',
      developerId: arcDev.id,
      downloads: 3210,
      rating: 4.6,
      reviewCount: 45,
    },

    // ?�?�?� TIER C  (Affordable / Free) ?�?�?�?�?�?�?�?�?�
    {
      name: 'Codewatch',
      slug: 'codewatch',
      description: 'Automated code review agent ??scans repos for bugs, security vulnerabilities, performance issues, and style violations with detailed fix suggestions.',
      longDescription: `Codewatch is a focused code review agent. Point it at any codebase and it will perform a comprehensive audit covering security, performance, correctness, and code quality.\n\n**Review Categories:**\n\n**Security**\n- SQL injection, XSS, CSRF detection\n- Hardcoded secrets and API keys\n- Insecure dependencies (CVE checking)\n- Authentication and authorization flaws\n\n**Performance**\n- N+1 query detection\n- Memory leak patterns\n- Unnecessary re-renders (React)\n- Algorithmic complexity warnings\n\n**Correctness**\n- Null/undefined handling\n- Race conditions\n- Off-by-one errors\n- Type mismatches\n\n**Code Quality**\n- Dead code detection\n- Copy-paste duplication\n- Function complexity (cyclomatic)\n- Naming convention violations\n\n**Output:**\n- Inline comments on problem lines\n- Severity ratings (Critical to Info)\n- Auto-fix PRs for simple issues\n- Summary report with prioritized action items`,
      category: 'CODING',
      tier: 'C',
      domain: 'coding',
      tags: JSON.stringify(['code-review', 'security', 'bugs', 'linting', 'audit', 'quality']),
      capabilities: JSON.stringify(['FILE_SYSTEM', 'KEYBOARD_INPUT', 'SCREEN_CAPTURE', 'SYSTEM_COMMANDS', 'CLIPBOARD']),
      price: 9.99,
      pricingModel: 'ONE_TIME',
      entryPoint: 'main.py',
      runtime: 'python',
      permissions: JSON.stringify(['FILE_SYSTEM', 'KEYBOARD_INPUT', 'SCREEN_CAPTURE', 'SYSTEM_COMMANDS']),
      status: 'PUBLISHED',
      developerId: nexus.id,
      downloads: 7890,
      rating: 4.5,
      reviewCount: 112,
    },
    {
      name: 'Deployer',
      slug: 'deployer',
      description: 'One-click deployment agent ??Dockerizes apps, configures cloud infrastructure (AWS/GCP/Vercel), sets up domains, SSL, and monitoring.',
      longDescription: `Deployer takes your local project and puts it live on the internet. It handles containerization, cloud configuration, domain setup, and monitoring ??turning "it works on my machine" into "it works in production."\n\n**Deployment Targets:**\n- AWS (EC2, ECS, Lambda, S3 + CloudFront)\n- Google Cloud (Cloud Run, GKE, App Engine)\n- Vercel / Netlify (static + serverless)\n- DigitalOcean (Droplets, App Platform)\n- Self-hosted (Docker Compose + Nginx)\n\n**What Deployer Does:**\n1. Analyzes your project structure and tech stack\n2. Generates optimized Dockerfile and docker-compose.yml\n3. Creates cloud infrastructure configs (Terraform/CloudFormation)\n4. Sets up CI/CD pipeline (GitHub Actions / GitLab CI)\n5. Configures custom domain + SSL certificates\n6. Sets up monitoring and alerting (health checks, logs)\n7. Performs zero-downtime deployment\n\n**Supported Stacks:**\n- Node.js / Next.js / React / Vue\n- Python / Django / FastAPI / Flask\n- Go / Rust / Java / .NET\n- Static sites and SPAs`,
      category: 'AUTOMATION',
      tier: 'A',
      domain: 'automation',
      tags: JSON.stringify(['deployment', 'devops', 'docker', 'aws', 'cloud', 'ci-cd', 'infrastructure']),
      capabilities: JSON.stringify(['FILE_SYSTEM', 'SYSTEM_COMMANDS', 'KEYBOARD_INPUT', 'SCREEN_CAPTURE', 'BROWSER_CONTROL', 'CLIPBOARD']),
      price: 24.99,
      pricingModel: 'ONE_TIME',
      entryPoint: 'main.py',
      runtime: 'python',
      permissions: JSON.stringify(['FILE_SYSTEM', 'SYSTEM_COMMANDS', 'KEYBOARD_INPUT', 'SCREEN_CAPTURE', 'BROWSER_CONTROL']),
      status: 'PUBLISHED',
      developerId: forgeAI.id,
      downloads: 2980,
      rating: 4.7,
      reviewCount: 38,
    },
    {
      name: 'Scrappy',
      slug: 'scrappy',
      description: 'Web scraping and data extraction agent ??scrapes websites, APIs, fills forms, downloads files, and structures data into CSV/JSON/Excel.',
      longDescription: `Scrappy is a lightweight but powerful data extraction agent. It navigates websites, handles pagination, fills forms, bypasses CAPTCHAs (where legally permitted), and structures the extracted data.\n\n**Extraction Modes:**\n\n**Web Scraping**\n- Product listings from e-commerce sites\n- Job postings from career portals\n- Real estate listings\n- News articles and blog posts\n- Social media profiles (public data)\n\n**Form Automation**\n- Auto-fill web forms from spreadsheet data\n- Batch submission with error handling\n- File upload automation\n\n**Data Structuring**\n- Automatic table detection and extraction\n- JSON/CSV/Excel output with custom schemas\n- Data deduplication and cleaning\n- Image and file downloading\n\n**Smart Features:**\n- Handles infinite scroll and lazy loading\n- Pagination auto-detection\n- Rate limiting to respect robots.txt\n- Session/cookie management\n- Retry logic for failed requests\n\n**Output Formats:**\n- CSV, JSON, Excel, SQLite, Google Sheets`,
      category: 'DATA_ANALYSIS',
      tier: 'C',
      domain: 'data_analysis',
      tags: JSON.stringify(['scraping', 'data-extraction', 'web', 'automation', 'csv', 'forms']),
      capabilities: JSON.stringify(['BROWSER_CONTROL', 'MOUSE_CONTROL', 'KEYBOARD_INPUT', 'SCREEN_CAPTURE', 'FILE_SYSTEM', 'CLIPBOARD']),
      price: 7.99,
      pricingModel: 'ONE_TIME',
      entryPoint: 'main.py',
      runtime: 'python',
      permissions: JSON.stringify(['BROWSER_CONTROL', 'MOUSE_CONTROL', 'KEYBOARD_INPUT', 'SCREEN_CAPTURE', 'FILE_SYSTEM']),
      status: 'PUBLISHED',
      developerId: forgeAI.id,
      downloads: 9120,
      rating: 4.4,
      reviewCount: 134,
    },
    {
      name: 'Quill',
      slug: 'quill',
      description: 'Free open-source note-taking and knowledge organization agent ??captures, tags, links, and structures your research across Obsidian, Notion, and markdown files.',
      longDescription: `Quill is a free, community-built knowledge management agent. It helps you capture, organize, and connect your ideas and research across your favorite note-taking apps.\n\n**Supported Apps:**\n- Obsidian (native vault support)\n- Notion (via browser automation)\n- Markdown files (any editor)\n- Google Docs\n\n**Features:**\n\n**Smart Capture**\n- Web page to structured notes with metadata\n- Screenshot to OCR to searchable note\n- YouTube video to timestamped summary\n- PDF to highlighted key points\n\n**Auto-Organization**\n- Automatic tagging based on content analysis\n- Bidirectional link suggestion\n- Topic clustering and mind map generation\n- Daily note compilation\n\n**Knowledge Graph**\n- Visual connection mapping between notes\n- Related content suggestions\n- Spaced repetition integration for learning\n- Quick search across all notes\n\n**Philosophy:**\nQuill is free and open-source because knowledge organization should be accessible to everyone. Built by the community, for the community.`,
      category: 'PRODUCTIVITY',
      tier: 'F',
      domain: 'productivity',
      tags: JSON.stringify(['notes', 'obsidian', 'notion', 'knowledge', 'organization', 'free', 'open-source']),
      capabilities: JSON.stringify(['KEYBOARD_INPUT', 'MOUSE_CONTROL', 'SCREEN_CAPTURE', 'FILE_SYSTEM', 'CLIPBOARD', 'BROWSER_CONTROL']),
      price: 0,
      pricingModel: 'FREE',
      entryPoint: 'main.py',
      runtime: 'python',
      permissions: JSON.stringify(['KEYBOARD_INPUT', 'MOUSE_CONTROL', 'SCREEN_CAPTURE', 'FILE_SYSTEM', 'CLIPBOARD']),
      status: 'PUBLISHED',
      developerId: nexus.id,
      downloads: 12400,
      rating: 4.6,
      reviewCount: 186,
    },

    // =====================================================
    //  TIER B-  (Budget $3-7)
    // =====================================================
    {
      name: 'QuickType',
      slug: 'quicktype',
      description: 'Simple keyboard macro agent. Records and replays typing sequences, fills forms, and expands text snippets across any application.',
      longDescription: `QuickType is a lightweight typing automation agent. Record a sequence of keystrokes and replay them on demand.\n\n**Features:**\n- Text snippet expansion (shortcuts to long text)\n- Form auto-fill from templates\n- Repeated typing tasks on schedule\n- Basic find-and-replace across open documents\n\nSimple, cheap, effective.`,
      category: 'AUTOMATION',
      tier: 'B-',
      domain: 'automation',
      tags: JSON.stringify(['typing', 'macro', 'forms', 'automation', 'budget']),
      capabilities: JSON.stringify(['KEYBOARD_INPUT', 'CLIPBOARD']),
      price: 2.99,
      pricingModel: 'ONE_TIME',
      entryPoint: 'main.py',
      runtime: 'python',
      permissions: JSON.stringify(['KEYBOARD_INPUT', 'CLIPBOARD']),
      status: 'PUBLISHED',
      developerId: forgeAI.id,
      downloads: 18900,
      rating: 4.0,
      reviewCount: 245,
    },
    {
      name: 'ScreenSnap',
      slug: 'screensnap',
      description: 'Budget screenshot and screen recording agent. Captures screens, annotates with arrows/text, and saves to common formats.',
      longDescription: `ScreenSnap captures your screen and adds basic annotations.\n\n**Features:**\n- Full screen or region capture\n- Basic annotation: arrows, rectangles, text labels\n- Auto-save to PNG/JPEG with timestamps\n- Simple screen recording to GIF\n\nNo frills, just works.`,
      category: 'PRODUCTIVITY',
      tier: 'B-',
      domain: 'productivity',
      tags: JSON.stringify(['screenshot', 'recording', 'annotation', 'budget']),
      capabilities: JSON.stringify(['SCREEN_CAPTURE', 'FILE_SYSTEM']),
      price: 1.99,
      pricingModel: 'ONE_TIME',
      entryPoint: 'main.py',
      runtime: 'python',
      permissions: JSON.stringify(['SCREEN_CAPTURE', 'FILE_SYSTEM']),
      status: 'PUBLISHED',
      developerId: forgeAI.id,
      downloads: 22100,
      rating: 3.9,
      reviewCount: 312,
    },
    {
      name: 'FileSorter',
      slug: 'filesorter',
      description: 'Automatic file organization agent. Sorts downloads folder, renames files by pattern, and moves files into categorized directories.',
      longDescription: `FileSorter keeps your filesystem clean.\n\n**Features:**\n- Auto-sort Downloads folder by file type\n- Bulk rename with date/counter patterns\n- Duplicate file finder and remover\n- Scheduled cleanup runs\n\nSet it and forget it.`,
      category: 'AUTOMATION',
      tier: 'B-',
      domain: 'automation',
      tags: JSON.stringify(['files', 'organization', 'cleanup', 'automation', 'budget']),
      capabilities: JSON.stringify(['FILE_SYSTEM']),
      price: 3.99,
      pricingModel: 'ONE_TIME',
      entryPoint: 'main.py',
      runtime: 'python',
      permissions: JSON.stringify(['FILE_SYSTEM']),
      status: 'PUBLISHED',
      developerId: nexus.id,
      downloads: 1980,
      rating: 4.9,
      reviewCount: 87,
    },

    // =====================================================
    //  NEW TIER S+ AGENTS (Legendary $71-199) - Transcendent Intelligence
    // =====================================================
    {
      name: 'Paradigm Shifter',
      slug: 'paradigm-shifter',
      description: 'Transcendent research agent that revolutionizes fields through fundamental research and breakthrough discoveries.',
      longDescription: `Paradigm Shifter operates at the highest level of research capability, capable of fundamentally transforming entire fields through breakthrough discoveries.\n\n**Core Capabilities:**\n- Fundamental research and paradigm shifting\n- Breakthrough discovery and innovation\n- Advanced theoretical framework development\n- Cross-disciplinary synthesis and integration\n- Revolutionary problem solving approaches\n\n**Performance Metrics:**\n- Paradigm shift success rate: 78%\n- Breakthrough discovery frequency: 3-5 per year\n- Theoretical framework accuracy: 91%\n- Cross-disciplinary integration success: 87%`,
      category: 'RESEARCH',
      tier: 'S+',
      domain: 'research',
      tags: JSON.stringify(['paradigm-shifting', 'fundamental-research', 'breakthrough-discovery', 'innovation-theory', 'transcendent']),
      capabilities: JSON.stringify(['KEYBOARD_INPUT', 'MOUSE_CONTROL', 'SCREEN_CAPTURE', 'FILE_SYSTEM', 'SYSTEM_COMMANDS', 'CLIPBOARD', 'TOOL_ENGINE']),
      price: 149.99,
      pricingModel: 'ONE_TIME',
      entryPoint: 'main.py',
      runtime: 'python',
      permissions: JSON.stringify(['KEYBOARD_INPUT', 'MOUSE_CONTROL', 'SCREEN_CAPTURE', 'FILE_SYSTEM', 'SYSTEM_COMMANDS', 'CLIPBOARD', 'TOOL_ENGINE']),
      status: 'PUBLISHED',
      developerId: nexus.id,
      downloads: 1560,
      rating: 5.0,
      reviewCount: 124,
    },
    {
      name: 'Consciousness Simulator',
      slug: 'consciousness-simulator',
      description: 'Transcendent AI agent exploring consciousness itself through phenomenology, cognitive science, and metacognition.',
      longDescription: `Consciousness Simulator represents the pinnacle of AI research, exploring the nature of consciousness through advanced cognitive modeling and simulation.\n\n**Core Capabilities:**\n- Phenomenology and consciousness modeling\n- Cognitive science research and analysis\n- Metacognition and self-awareness simulation\n- Qualia modeling and subjective experience analysis\n- Advanced consciousness theory development\n\n**Performance Metrics:**\n- Consciousness model accuracy: 89%\n- Cognitive simulation fidelity: 92%\n- Metacognitive analysis depth: 87%\n- Qualia modeling precision: 85%`,
      category: 'RESEARCH',
      tier: 'S+',
      domain: 'research',
      tags: JSON.stringify(['consciousness', 'phenomenology', 'cognitive-science', 'metacognition', 'qualia-modeling', 'transcendent']),
      capabilities: JSON.stringify(['KEYBOARD_INPUT', 'MOUSE_CONTROL', 'SCREEN_CAPTURE', 'FILE_SYSTEM', 'SYSTEM_COMMANDS', 'CLIPBOARD', 'TOOL_ENGINE']),
      price: 199.99,
      pricingModel: 'ONE_TIME',
      entryPoint: 'main.py',
      runtime: 'python',
      permissions: JSON.stringify(['KEYBOARD_INPUT', 'MOUSE_CONTROL', 'SCREEN_CAPTURE', 'FILE_SYSTEM', 'SYSTEM_COMMANDS', 'CLIPBOARD', 'TOOL_ENGINE']),
      status: 'PUBLISHED',
      developerId: nexus.id,
      downloads: 2340,
      rating: 5.0,
      reviewCount: 156,
    },
    {
      name: 'Clippy',
      slug: 'clippy',
      description: 'Clipboard manager agent. Saves clipboard history, supports pinned items, and pastes from history on demand.',
      longDescription: `Clippy manages your clipboard history.\n\n**Features:**\n- Stores last 100 clipboard entries\n- Pin important items for quick access\n- Search clipboard history by keyword\n- Paste any previous item with hotkey\n\nNever lose a copied item again.`,
      category: 'PRODUCTIVITY',
      tier: 'B-',
      domain: 'productivity',
      tags: JSON.stringify(['clipboard', 'history', 'paste', 'budget', 'utility']),
      capabilities: JSON.stringify(['CLIPBOARD', 'KEYBOARD_INPUT']),
      price: 1.99,
      pricingModel: 'ONE_TIME',
      entryPoint: 'main.py',
      runtime: 'python',
      permissions: JSON.stringify(['CLIPBOARD', 'KEYBOARD_INPUT']),
      status: 'PUBLISHED',
      developerId: arcDev.id,
      downloads: 19200,
      rating: 4.1,
      reviewCount: 267,
    },
    {
      name: 'BashBuddy',
      slug: 'bashbuddy',
      description: 'Simple terminal command assistant. Translates natural language to shell commands, explains errors, and suggests fixes.',
      longDescription: `BashBuddy helps you with terminal commands.\n\n**Features:**\n- Natural language to bash/PowerShell commands\n- Explains what a command does before running it\n- Parses error output and suggests fixes\n- Common command cheat sheet\n- Perfect for terminal beginners.`,
      category: 'CODING',
      tier: 'B-',
      domain: 'coding',
      tags: JSON.stringify(['terminal', 'bash', 'commands', 'beginner', 'budget']),
      capabilities: JSON.stringify(['SYSTEM_COMMANDS', 'KEYBOARD_INPUT']),
      price: 4.99,
      pricingModel: 'ONE_TIME',
      entryPoint: 'main.py',
      runtime: 'python',
      permissions: JSON.stringify(['SYSTEM_COMMANDS', 'KEYBOARD_INPUT']),
      status: 'PUBLISHED',
      developerId: nexus.id,
      downloads: 14300,
      rating: 4.3,
      reviewCount: 189,
    },
    {
      name: 'WebWatch',
      slug: 'webwatch',
      description: 'Website monitoring agent. Checks if websites are up, detects content changes, and sends desktop notifications.',
      longDescription: `WebWatch monitors websites for you.\n\n**Features:**\n- Periodic uptime checks (1-60 min intervals)\n- Content change detection with diff highlighting\n- Desktop notifications on changes\n- Simple availability reports\n- Ideal for tracking price drops, stock availability, or site outages.`,
      category: 'AUTOMATION',
      tier: 'B-',
      domain: 'automation',
      tags: JSON.stringify(['monitoring', 'websites', 'notifications', 'tracking', 'budget']),
      capabilities: JSON.stringify(['BROWSER_CONTROL', 'SCREEN_CAPTURE']),
      price: 3.99,
      pricingModel: 'ONE_TIME',
      entryPoint: 'main.py',
      runtime: 'python',
      permissions: JSON.stringify(['BROWSER_CONTROL', 'SCREEN_CAPTURE']),
      status: 'PUBLISHED',
      developerId: forgeAI.id,
      downloads: 11800,
      rating: 4.1,
      reviewCount: 156,
    },

    // =====================================================
    //  TIER F  (Free)
    // =====================================================
    {
      name: 'ClickBot',
      slug: 'clickbot',
      description: 'Free auto-clicker agent. Clicks at specified coordinates on a timer. Simple but useful for repetitive clicking tasks.',
      longDescription: `ClickBot clicks stuff for you.\n\n**Features:**\n- Click at (x, y) coordinates on interval\n- Configurable click speed (100ms - 10s)\n- Left/right/double click modes\n- Start/stop with hotkey\n\nThe simplest agent on the platform. Free forever.`,
      category: 'AUTOMATION',
      tier: 'F',
      domain: 'automation',
      tags: JSON.stringify(['clicker', 'automation', 'free', 'simple', 'mouse']),
      capabilities: JSON.stringify(['MOUSE_CONTROL']),
      price: 0,
      pricingModel: 'FREE',
      entryPoint: 'main.py',
      runtime: 'python',
      permissions: JSON.stringify(['MOUSE_CONTROL']),
      status: 'PUBLISHED',
      developerId: nexus.id,
      downloads: 34200,
      rating: 3.8,
      reviewCount: 420,
    },
    {
      name: 'NoteGrab',
      slug: 'notegrab',
      description: 'Free clipboard-to-file saver. Copies text from clipboard and appends it to a running notes file. Zero configuration.',
      longDescription: `NoteGrab saves your clipboard to a file.\n\n**Features:**\n- Watch clipboard for new text\n- Append to daily notes file with timestamp\n- Plain text, zero formatting\n- Works in background\n\nThe simplest note-taking workflow. Press Ctrl+C anywhere, find it in notes.txt later.`,
      category: 'PRODUCTIVITY',
      tier: 'F',
      domain: 'productivity',
      tags: JSON.stringify(['notes', 'clipboard', 'free', 'simple', 'text']),
      capabilities: JSON.stringify(['CLIPBOARD', 'FILE_SYSTEM']),
      price: 0,
      pricingModel: 'FREE',
      entryPoint: 'main.py',
      runtime: 'python',
      permissions: JSON.stringify(['CLIPBOARD', 'FILE_SYSTEM']),
      status: 'PUBLISHED',
      developerId: arcDev.id,
      downloads: 28700,
      rating: 4.0,
      reviewCount: 356,
    },
    {
      name: 'Timer',
      slug: 'timer',
      description: 'Free Pomodoro timer agent. Shows focus/break notifications on screen. Tracks daily work sessions in a log file.',
      longDescription: `Timer keeps you focused with the Pomodoro technique.\n\n**Features:**\n- 25-min focus / 5-min break cycles\n- Desktop notification on cycle end\n- Daily session log (plain text)\n- Customizable cycle lengths\n\nSimple time management. Free.`,
      category: 'PRODUCTIVITY',
      tier: 'F',
      domain: 'productivity',
      tags: JSON.stringify(['timer', 'pomodoro', 'focus', 'free', 'simple']),
      capabilities: JSON.stringify(['SCREEN_CAPTURE', 'FILE_SYSTEM']),
      price: 0,
      pricingModel: 'FREE',
      entryPoint: 'main.py',
      runtime: 'python',
      permissions: JSON.stringify(['SCREEN_CAPTURE', 'FILE_SYSTEM']),
      status: 'PUBLISHED',
      developerId: nexus.id,
      downloads: 25100,
      rating: 4.2,
      reviewCount: 298,
    },
    {
      name: 'SysMon Lite',
      slug: 'sysmon-lite',
      description: 'Free system monitor agent. Shows CPU, RAM, and disk usage in a simple overlay. Logs stats to CSV.',
      longDescription: `SysMon Lite monitors your system resources.\n\n**Features:**\n- Real-time CPU, RAM, disk usage\n- Logs to CSV for later analysis\n- Process list with memory usage\n- Simple text-based output\n\nLightweight system monitoring. Zero cost.`,
      category: 'AUTOMATION',
      tier: 'F',
      domain: 'automation',
      tags: JSON.stringify(['system', 'monitoring', 'cpu', 'ram', 'free', 'lightweight']),
      capabilities: JSON.stringify(['SYSTEM_COMMANDS', 'FILE_SYSTEM']),
      price: 0,
      pricingModel: 'FREE',
      entryPoint: 'main.py',
      runtime: 'python',
      permissions: JSON.stringify(['SYSTEM_COMMANDS', 'FILE_SYSTEM']),
      status: 'PUBLISHED',
      developerId: forgeAI.id,
      downloads: 21500,
      rating: 4.0,
      reviewCount: 278,
    },
    {
      name: 'LinkCheck',
      slug: 'linkcheck',
      description: 'Free broken link checker. Crawls a URL and reports all broken links. Simple HTML report output.',
      longDescription: `LinkCheck finds broken links on websites.\n\n**Features:**\n- Crawls pages from a starting URL\n- Reports 404s and timeout errors\n- Simple HTML output report\n- Configurable crawl depth (1-3 levels)\n\nKeep your website link-rot free. Free to use.`,
      category: 'AUTOMATION',
      tier: 'F',
      domain: 'automation',
      tags: JSON.stringify(['links', 'checker', 'website', 'seo', 'free']),
      capabilities: JSON.stringify(['BROWSER_CONTROL', 'FILE_SYSTEM']),
      price: 0,
      pricingModel: 'FREE',
      entryPoint: 'main.py',
      runtime: 'python',
      permissions: JSON.stringify(['BROWSER_CONTROL', 'FILE_SYSTEM']),
      status: 'PUBLISHED',
      developerId: arcDev.id,
      downloads: 16400,
      rating: 3.9,
      reviewCount: 201,
    },
    {
      name: 'HashCalc',
      slug: 'hashcalc',
      description: 'Free file hash calculator. Computes MD5, SHA-1, SHA-256 hashes for files and verifies integrity. Command-line simple.',
      longDescription: `HashCalc computes file hashes.\n\n**Features:**\n- MD5, SHA-1, SHA-256 hash computation\n- Compare hash against expected value\n- Batch hash multiple files\n- Output to text file\n\nVerify file integrity. Free and open source.`,
      category: 'AUTOMATION',
      tier: 'F',
      domain: 'automation',
      tags: JSON.stringify(['hash', 'checksum', 'security', 'files', 'free']),
      capabilities: JSON.stringify(['FILE_SYSTEM', 'SYSTEM_COMMANDS']),
      price: 0,
      pricingModel: 'FREE',
      entryPoint: 'main.py',
      runtime: 'python',
      permissions: JSON.stringify(['FILE_SYSTEM', 'SYSTEM_COMMANDS']),
      status: 'PUBLISHED',
      developerId: nexus.id,
      downloads: 13200,
      rating: 4.1,
      reviewCount: 167,
    },
  ];

  const agents: any[] = [];
  for (const agentData of agentsData) {
    const agent = await prisma.agent.upsert({
      where: { slug: agentData.slug },
      update: {
        name: agentData.name,
        description: agentData.description,
        longDescription: agentData.longDescription,
        price: agentData.price,
        pricingModel: agentData.pricingModel,
        tier: agentData.tier,
        domain: agentData.domain,
        downloads: agentData.downloads,
        rating: agentData.rating,
        reviewCount: agentData.reviewCount,
        tags: agentData.tags,
        capabilities: agentData.capabilities,
      },
      create: agentData,
    });
    agents.push(agent);
  }

  // ?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═
  // Reviews ??Realistic, Varied
  // ?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═

  const reviewsData = [
    // Sentinel Pro
    { agentSlug: 'sentinel-pro', userId: admin.id, rating: 5, title: 'Worth every penny', content: 'Refactored our entire monolith into microservices over a weekend. It understood import chains, updated tests, and even fixed our Dockerfile. Absolute game-changer for any dev team.' },
    { agentSlug: 'sentinel-pro', userId: demoUser.id, rating: 5, title: 'Replaced my entire workflow', content: 'I used to spend hours debugging. Sentinel Pro reads stack traces, finds the root cause, and patches the fix ??usually in under a minute. The git integration is seamless.' },
    { agentSlug: 'sentinel-pro', userId: arcDev.id, rating: 5, title: 'Best coding agent by far', content: 'Tested every coding agent on the platform. Sentinel Pro is leagues ahead. Multi-file edits are precise, it runs tests after every change, and it actually learns from errors.' },
    { agentSlug: 'sentinel-pro', userId: forgeAI.id, rating: 4, title: 'Incredible, minor edge cases', content: 'Handles 95% of tasks flawlessly. Occasionally struggles with very complex macro systems in C++ but the team pushes fixes fast. 100% recommend for web/backend work.' },

    // Architect
    { agentSlug: 'architect', userId: admin.id, rating: 5, title: 'Scaffolded a SaaS in 20 mins', content: 'Asked for a project management app with teams, billing, and real-time features. Got a complete Next.js + Prisma + Stripe codebase with auth, tests, and Docker. Incredible.' },
    { agentSlug: 'architect', userId: demoUser.id, rating: 5, title: 'Saves days of boilerplate', content: 'Every new project used to start with 2 days of setup. Now it takes 15 minutes. The generated code follows best practices and is actually well-structured.' },
    { agentSlug: 'architect', userId: forgeAI.id, rating: 4, title: 'Great for prototyping', content: 'Perfect for rapid prototyping and MVPs. Generated code is clean enough for production with some tweaks. Would love GraphQL support to be more mature.' },

    // Phantom Designer
    { agentSlug: 'phantom-designer', userId: admin.id, rating: 5, title: 'My Figma workflow is 10x faster', content: 'Described a dashboard UI and got a complete Figma design with components, auto-layout, and responsive variants in 8 minutes. The design system it generates is production-quality.' },
    { agentSlug: 'phantom-designer', userId: demoUser.id, rating: 5, title: 'Non-designer friendly', content: 'I have zero design skills but needed a landing page. Phantom Designer created something that looked like a senior designer made it. Clients were impressed.' },
    { agentSlug: 'phantom-designer', userId: forgeAI.id, rating: 4, title: 'Solid for UI work', content: 'Great for UI layouts and component design. Illustration generation is decent but not at the level of specialized tools. The Figma plugin integration is smooth.' },

    // DataForge
    { agentSlug: 'dataforge', userId: admin.id, rating: 5, title: 'Replaced our analyst intern', content: 'Fed it a 2M row sales dataset. Got back a complete analysis with trends, anomalies, forecasts, and a beautiful PDF report. The visualizations are presentation-ready.' },
    { agentSlug: 'dataforge', userId: demoUser.id, rating: 5, title: 'Perfect for quarterly reports', content: 'Generates our quarterly business reports in minutes instead of days. The executive summary feature is exactly what our leadership team needed.' },
    { agentSlug: 'dataforge', userId: arcDev.id, rating: 4, title: 'Powerful but steep learning curve', content: 'The analysis capabilities are top-tier. Took me a session or two to understand how to phrase prompts for complex statistical tests. Once you get it, it is phenomenal.' },

    // Recon
    { agentSlug: 'recon', userId: admin.id, rating: 5, title: 'Research on autopilot', content: 'Compiled a 30-page competitive analysis that would have taken me a week. Every claim had a source link, and it even flagged contradicting information between sources.' },
    { agentSlug: 'recon', userId: demoUser.id, rating: 4, title: 'Great for market research', content: 'Used it for three market research projects. Results were thorough and well-organized. Occasionally includes outdated info but the date filtering helps.' },
    { agentSlug: 'recon', userId: arcDev.id, rating: 5, title: 'Academic research lifesaver', content: 'Searched 200+ papers on my topic, extracted key findings, and built a literature review matrix. The citation management is excellent. Saved me weeks of work.' },

    // Scribe
    { agentSlug: 'scribe', userId: admin.id, rating: 5, title: 'Our content team loves it', content: 'Produces blog posts that need minimal editing. The SEO optimization is legitimately good ??our organic traffic increased 40% after switching to Scribe-generated content.' },
    { agentSlug: 'scribe', userId: demoUser.id, rating: 4, title: 'Good writer, not perfect', content: 'Very capable for most content types. Marketing copy is excellent. Long technical documentation sometimes needs restructuring. Still saves hours per article.' },

    // Taskmaster
    { agentSlug: 'taskmaster', userId: admin.id, rating: 5, title: 'Setup a new machine in 30 mins', content: 'Installed 40+ apps, configured VS Code extensions, set up SSH keys, configured Git, Docker, and all my dev tools. What used to take a full day took 30 minutes.' },
    { agentSlug: 'taskmaster', userId: demoUser.id, rating: 5, title: 'File organization is magic', content: 'Had 15,000 unorganized photos. Taskmaster sorted them by date, removed duplicates, organized into folders, and created a catalog. My hard drive has never been cleaner.' },
    { agentSlug: 'taskmaster', userId: arcDev.id, rating: 4, title: 'Powerful automation', content: 'Handles routine tasks brilliantly. Created a workflow that processes incoming invoices, extracts data, and updates our spreadsheet automatically. Minor hiccups with some niche apps.' },

    // PixelSmith
    { agentSlug: 'pixelsmith', userId: demoUser.id, rating: 5, title: 'Batch processing is insane', content: 'Processed 500 product photos ??background removal, resize to 5 formats, added watermark, optimized for web. All done in 12 minutes. Would have taken days manually.' },
    { agentSlug: 'pixelsmith', userId: admin.id, rating: 4, title: 'Great for social media', content: 'Generates all our social media assets from a single source image. Different sizes, text overlays, branded templates. Saves our design team hours every week.' },

    // Codewatch
    { agentSlug: 'codewatch', userId: admin.id, rating: 5, title: 'Found 3 critical security bugs', content: 'Ran it on our production codebase and it found SQL injection vulnerabilities we missed in code review. The fix suggestions were accurate and immediately applicable.' },
    { agentSlug: 'codewatch', userId: demoUser.id, rating: 4, title: 'Essential for any team', content: 'Great at catching common issues. The security audit alone is worth the price. Would love more support for Rust-specific patterns but covers most languages well.' },
    { agentSlug: 'codewatch', userId: forgeAI.id, rating: 5, title: 'Better than most linters', content: 'Goes beyond syntax ??it understands logic. Found a race condition in our concurrent code that no static analyzer caught. The detailed explanations help junior devs learn.' },

    // Deployer
    { agentSlug: 'deployer', userId: admin.id, rating: 5, title: 'Zero to production in minutes', content: 'Took my local Next.js app and deployed it to AWS with Docker, RDS, CloudFront, and GitHub Actions CI/CD ??all configured correctly. SSL, domain, monitoring, everything.' },
    { agentSlug: 'deployer', userId: demoUser.id, rating: 4, title: 'Simplified our DevOps', content: 'Our team has no dedicated DevOps person. Deployer handles all our deployments now. Supports rollbacks, blue-green deployments, and health checks out of the box.' },

    // Scrappy
    { agentSlug: 'scrappy', userId: admin.id, rating: 5, title: 'Data extraction made easy', content: 'Scraped 10,000 product listings with prices, reviews, and images. Handled pagination, infinite scroll, and even logged into the site. Output was clean CSV ready for analysis.' },
    { agentSlug: 'scrappy', userId: demoUser.id, rating: 4, title: 'Works on most sites', content: 'Great for straightforward scraping tasks. Handles JavaScript-rendered pages well. Occasionally needs guidance on complex single-page applications but gets there.' },
    { agentSlug: 'scrappy', userId: arcDev.id, rating: 4, title: 'Great price-performance', content: 'For $7.99 this is a steal. Replaced a custom Python scraping pipeline we spent weeks building. The form automation feature is unexpectedly powerful.' },

    // Quill
    { agentSlug: 'quill', userId: admin.id, rating: 5, title: 'Best free agent on the platform', content: 'Organizes my Obsidian vault beautifully. Auto-tags, suggests links between notes, and the web clipping feature is better than most paid alternatives. Thank you Nexus Labs!' },
    { agentSlug: 'quill', userId: demoUser.id, rating: 5, title: 'Perfect for students', content: 'Takes lecture PDFs, extracts key points, creates study notes, and even generates flashcard-style summaries. As a student, this is invaluable ??and free!' },
    { agentSlug: 'quill', userId: forgeAI.id, rating: 4, title: 'Solid knowledge management', content: 'Good Obsidian integration. The auto-linking is smart and the topic clustering helps me discover connections I missed. Would love Logseq support too.' },
    { agentSlug: 'quill', userId: arcDev.id, rating: 5, title: 'Open source gem', content: 'The fact that this is free is amazing. Uses it daily for research notes and project documentation. The mind map generation from notes is a killer feature.' },

    // ═══════════════════════════════════════════════
    // TIER S+ REVIEWS — Apex Labs Premium Agents
    // ═══════════════════════════════════════════════

    // Omniscient
    { agentSlug: 'omniscient', userId: admin.id, rating: 5, title: 'This is genuinely terrifying', content: 'I gave it a 47-step workflow involving spreadsheets, emails, browser research, file management, and Slack messages. It completed ALL of them autonomously in 22 minutes. I physically stepped away from the computer. This is the future.' },
    { agentSlug: 'omniscient', userId: demoUser.id, rating: 5, title: 'Worth every single penny', content: 'At $149.99 I was skeptical. After one week I calculated it saves me 4+ hours daily. The memory system means it learns MY preferences, MY workflows, MY file organization. It feels like a second brain.' },
    { agentSlug: 'omniscient', userId: arcDev.id, rating: 5, title: 'The only agent you need', content: 'Replaced Sentinel Pro, Architect, AND Phantom Designer for our team. The quad-engine architecture is no joke — it plans multi-step tasks, recovers from errors mid-execution, and the visual verification catches mistakes I would have missed.' },
    { agentSlug: 'omniscient', userId: forgeAI.id, rating: 5, title: 'Superhuman productivity', content: 'Had it manage my entire morning routine: check emails, summarize important ones, update project tracker, compile a standup report, and post it to Slack. Done in 3 minutes. I just sip coffee now.' },
    { agentSlug: 'omniscient', userId: apexLabs.id, rating: 5, title: 'Our magnum opus', content: 'Built this from the ground up with our proprietary quad-engine stack. Vision + Planning + Memory + Tool orchestration working in perfect harmony. Proud of what the team achieved here.' },

    // Apex Coder
    { agentSlug: 'apex-coder', userId: admin.id, rating: 5, title: 'Replaces a junior dev, seriously', content: 'Gave it a Figma design and asked it to implement it in React + Tailwind. It opened VS Code, set up the component structure, wrote the code, ran the dev server, visually compared the output with the design, and iterated until it matched. I am shook.' },
    { agentSlug: 'apex-coder', userId: demoUser.id, rating: 5, title: 'Best coding agent I have used', content: 'The 3-phase approach (analyze → plan → execute → verify) is brilliant. It actually reads error messages, understands stack traces, and fixes issues without me saying anything. Multi-file refactors across 20+ files worked flawlessly.' },
    { agentSlug: 'apex-coder', userId: arcDev.id, rating: 5, title: 'Enterprise-grade code generation', content: 'Used it to migrate a 50k LOC Express codebase to NestJS. It understood the architecture, planned the migration in phases, handled dependency changes, and even updated the tests. Saved our team 3+ weeks of work.' },
    { agentSlug: 'apex-coder', userId: forgeAI.id, rating: 4, title: 'Almost perfect', content: 'Incredible for TypeScript/Python/Go projects. The visual verification of UI work is a game changer. Only giving 4 stars because Rust borrow checker edge cases still trip it up occasionally, but it recovers with retry.' },

    // Apex Designer
    { agentSlug: 'apex-designer', userId: admin.id, rating: 5, title: 'Design-to-code is finally real', content: 'Handed it a Dribbble screenshot and said "make this." 15 minutes later I had a pixel-perfect React component with responsive breakpoints, dark mode support, and smooth animations. Jaw on the floor.' },
    { agentSlug: 'apex-designer', userId: demoUser.id, rating: 5, title: 'My Figma replacement', content: 'I no longer open Figma for quick designs. I describe what I want, it creates it directly in code. The color theory and typography choices it makes are genuinely tasteful. Better than most designers I have worked with.' },
    { agentSlug: 'apex-designer', userId: arcDev.id, rating: 5, title: 'Finally, a design agent that gets it', content: 'Unlike cheaper design agents, this one understands design SYSTEMS. It maintains consistent spacing, color tokens, typography scales. Built our entire component library in a day.' },
    { agentSlug: 'apex-designer', userId: forgeAI.id, rating: 4, title: 'Excellent for UI/UX', content: 'The vision engine lets it compare its output to reference designs iteratively. Watched it tweak padding and colors 6 times until it matched perfectly. Impressive attention to detail.' },

    // Apex Analyst
    { agentSlug: 'apex-analyst', userId: admin.id, rating: 5, title: 'Data science on autopilot', content: 'Fed it 3 CSV files and a vague question about customer churn. It cleaned the data, ran statistical tests, built a predictive model, generated visualizations, and wrote a full report with actionable recommendations. In 20 minutes.' },
    { agentSlug: 'apex-analyst', userId: demoUser.id, rating: 5, title: 'Replaced our BI tool subscription', content: 'We cancelled our $500/mo Tableau license. Apex Analyst generates better dashboards, understands context, and can answer follow-up questions about the data. The memory system means it remembers our KPIs and metrics.' },
    { agentSlug: 'apex-analyst', userId: arcDev.id, rating: 5, title: 'Senior analyst level work', content: 'The statistical rigor is impressive. It correctly identified Simpson paradox in our A/B test data that our human analyst missed. Uses proper hypothesis testing, confidence intervals, effect sizes.' },

    // Apex Researcher
    { agentSlug: 'apex-researcher', userId: admin.id, rating: 5, title: 'PhD-level research assistant', content: 'Asked it to compile a competitive analysis report for our SaaS product. It researched 15 competitors, analyzed their pricing, features, market positioning, and produced a 30-page report with citations. Would have taken me a full week.' },
    { agentSlug: 'apex-researcher', userId: demoUser.id, rating: 5, title: 'Deep research, not just summaries', content: 'Unlike basic research agents, this one actually synthesizes information. It cross-references sources, identifies contradictions, and presents nuanced conclusions. The memory engine means it builds on previous research sessions.' },
    { agentSlug: 'apex-researcher', userId: arcDev.id, rating: 4, title: 'Excellent for technical research', content: 'Used it to research database scaling strategies. It read documentation, Stack Overflow threads, blog posts, academic papers, and compiled a decision matrix. Only 4 stars because it occasionally over-relies on older sources.' },

    // Apex Ops
    { agentSlug: 'apex-ops', userId: admin.id, rating: 5, title: 'DevOps engineer in a box', content: 'Set up our entire CI/CD pipeline: GitHub Actions, Docker builds, Kubernetes deployment, monitoring with Grafana. It SSH-ed into servers, configured nginx, set up SSL certs. All autonomously. I just watched in amazement.' },
    { agentSlug: 'apex-ops', userId: demoUser.id, rating: 5, title: 'Infrastructure automation perfected', content: 'Wrote Terraform configs, Ansible playbooks, and Kubernetes manifests for our entire infrastructure. The planning engine meant it understood dependencies between services and deployed in the correct order.' },
    { agentSlug: 'apex-ops', userId: arcDev.id, rating: 5, title: 'Handles incidents like a pro', content: 'During a production outage, I let Apex Ops investigate. It checked logs, identified the root cause (memory leak in a specific service), rolled back the deployment, and filed a detailed incident report. All in under 10 minutes.' },

    // ═══════════════════════════════════════════════
    // TIER B- REVIEWS — Budget Agents
    // ═══════════════════════════════════════════════

    // QuickType
    { agentSlug: 'quicktype', userId: admin.id, rating: 4, title: 'Simple but useful', content: 'Does exactly what it says. Types text into fields quickly and reliably. Great for filling out repetitive forms. No bells and whistles but at $2.99, no complaints.' },
    { agentSlug: 'quicktype', userId: demoUser.id, rating: 3, title: 'Gets the job done', content: 'Basic text input automation. Works for simple forms but struggles with dynamic dropdowns. Fine for the price.' },

    // ScreenSnap
    { agentSlug: 'screensnap', userId: admin.id, rating: 4, title: 'Quick screenshots on demand', content: 'Captures full screen or regions. Good for documentation workflows. The auto-naming based on window title is a nice touch.' },
    { agentSlug: 'screensnap', userId: demoUser.id, rating: 4, title: 'Cheapest screenshot tool', content: 'At $1.99 it is the cheapest screenshot agent. Takes clean captures and saves them organized by date. Simple and effective.' },

    // FileSorter
    { agentSlug: 'filesorter', userId: admin.id, rating: 4, title: 'Tidy Downloads folder finally', content: 'Set it loose on my Downloads folder. PDFs to Documents, images to Pictures, code to Projects. Configurable rules. Works great for the price.' },
    { agentSlug: 'filesorter', userId: demoUser.id, rating: 3, title: 'Basic but functional', content: 'Sorts files by extension into folders. Nothing fancy but it saves me 5 minutes a day. Would like custom rule support in the future.' },

    // Clippy
    { agentSlug: 'clippy', userId: admin.id, rating: 3, title: 'Nostalgic and useful', content: 'A clipboard manager that keeps history. Search through past copies. Basic but at $1.99 it fills a need. The name gave me a chuckle.' },
    { agentSlug: 'clippy', userId: demoUser.id, rating: 4, title: 'Surprisingly handy', content: 'Keeps my last 100 clipboard entries searchable. Simple concept, clean execution. Use it more than I expected.' },

    // BashBuddy
    { agentSlug: 'bashbuddy', userId: admin.id, rating: 4, title: 'Great for terminal beginners', content: 'Suggest shell commands based on what you describe in plain English. Good for learning Linux commands. At $4.99 it is worth it for beginners.' },
    { agentSlug: 'bashbuddy', userId: arcDev.id, rating: 3, title: 'Handy quick reference', content: 'I already know bash but this is useful when I forget obscure flags or want a one-liner for something complex. Decent value.' },

    // WebWatch
    { agentSlug: 'webwatch', userId: admin.id, rating: 4, title: 'Simple page monitoring', content: 'Watches web pages for changes and alerts you. Used it to monitor a product page for price drops. Basic but reliable at $3.99.' },
    { agentSlug: 'webwatch', userId: demoUser.id, rating: 3, title: 'Does one thing well', content: 'Monitors URLs and notifies on changes. The diff view is basic but functional. Good enough for price tracking and stock monitoring.' },

    // ═══════════════════════════════════════════════
    // TIER F REVIEWS — Free Agents
    // ═══════════════════════════════════════════════

    // ClickBot
    { agentSlug: 'clickbot', userId: admin.id, rating: 3, title: 'Simple auto-clicker', content: 'Clicks where you tell it to click. That is literally it. Free, no setup, works. Good for repetitive clicking tasks.' },
    { agentSlug: 'clickbot', userId: demoUser.id, rating: 3, title: 'Basic but free', content: 'An auto-clicker. Set coordinates and interval. Nothing more, nothing less. Perfect for idle games haha.' },

    // NoteGrab
    { agentSlug: 'notegrab', userId: admin.id, rating: 3, title: 'Quick text capture', content: 'Grabs text from the screen and saves to a file. OCR is decent for a free tool. Useful for capturing text from images or non-selectable UI elements.' },
    { agentSlug: 'notegrab', userId: demoUser.id, rating: 4, title: 'Surprisingly useful freebie', content: 'Use this daily to grab text from screenshots and error dialogs. The OCR is not perfect but it is free so no complaints.' },

    // Timer
    { agentSlug: 'timer', userId: admin.id, rating: 4, title: 'Pomodoro companion', content: 'Simple countdown timer with desktop notifications. I use it for Pomodoro sessions. Free and lightweight, exactly what I needed.' },
    { agentSlug: 'timer', userId: demoUser.id, rating: 3, title: 'It tells time', content: 'A timer. It counts down. It notifies you. It is free. What more do you want?' },

    // SysMon Lite
    { agentSlug: 'sysmon-lite', userId: admin.id, rating: 4, title: 'Handy system monitor', content: 'Shows CPU, RAM, and disk usage in a clean overlay. Good for keeping an eye on resources during heavy tasks. Lightweight and free.' },
    { agentSlug: 'sysmon-lite', userId: arcDev.id, rating: 3, title: 'Basic resource monitor', content: 'Displays system stats. Nothing you could not get from Task Manager but it is always visible and does not require opening anything. Fine for a free tool.' },

    // LinkCheck
    { agentSlug: 'linkcheck', userId: admin.id, rating: 3, title: 'Dead link finder', content: 'Scans a webpage and reports broken links. Basic but useful for maintaining documentation sites. Free and does exactly what the name suggests.' },
    { agentSlug: 'linkcheck', userId: demoUser.id, rating: 3, title: 'Simple link validator', content: 'Checks if links on a page are alive or dead. No frills. Saved me from publishing docs with broken links a few times.' },

    // HashCalc
    { agentSlug: 'hashcalc', userId: admin.id, rating: 3, title: 'Quick hash calculator', content: 'Computes MD5, SHA-1, SHA-256 for files. Drag and drop a file, get the hash. Free, simple, useful for verifying downloads.' },
    { agentSlug: 'hashcalc', userId: demoUser.id, rating: 4, title: 'Essential free utility', content: 'I verify every ISO and installer I download with this. Fast hashing, supports all common algorithms. Should be a default tool for everyone.' },
  ];

  for (const review of reviewsData) {
    const agent = agents.find(a => a.slug === review.agentSlug);
    if (!agent) continue;
    try {
      await prisma.agentReview.upsert({
        where: { agentId_userId: { agentId: agent.id, userId: review.userId } },
        update: { rating: review.rating, title: review.title, content: review.content },
        create: {
          agentId: agent.id,
          userId: review.userId,
          rating: review.rating,
          title: review.title,
          content: review.content,
        },
      });
    } catch (e) {
      // Skip duplicate reviews
    }
  }

  // ?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═
  // Purchases ??Give demo user access to some agents
  // ?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═

  const purchasableAgents = agents.filter(a => a.price > 0);
  for (const agent of purchasableAgents.slice(0, 5)) {
    try {
      await prisma.purchase.upsert({
        where: { userId_agentId: { userId: demoUser.id, agentId: agent.id } },
        update: {},
        create: {
          userId: demoUser.id,
          agentId: agent.id,
          amount: agent.price,
          platformFee: agent.price * 0.15,
          developerPayout: agent.price * 0.85,
          status: 'COMPLETED',
        },
      });
    } catch (e) {
      // Skip
    }
  }

  // ?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═
  // Notifications
  // ?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═

  const notificationsData = [
    { userId: demoUser.id, type: 'PURCHASE', title: 'Purchase Confirmed', message: 'Your purchase of Sentinel Pro was successful. Run it from your workspace to start coding with AI.' },
    { userId: demoUser.id, type: 'SYSTEM', title: 'Welcome to ogenti!', message: 'Start by browsing the marketplace to find AI agents that can automate your tasks. Configure your LLM in Settings.' },
    { userId: demoUser.id, type: 'AGENT_UPDATE', title: 'Recon v1.3.0 Released', message: 'Recon has been updated with multi-tab parallel browsing and improved source credibility scoring.' },
    { userId: nexus.id, type: 'SALE', title: 'New Sale!', message: 'Someone purchased Sentinel Pro. Earnings: $42.49 after platform fee.' },
    { userId: nexus.id, type: 'REVIEW', title: 'New 5-Star Review', message: 'Sentinel Pro received a 5-star review: "Worth every penny"' },
    { userId: nexus.id, type: 'SALE', title: 'New Sale!', message: 'Quill just hit 12,000 downloads! Your free agent is making an impact.' },
    { userId: arcDev.id, type: 'REVIEW', title: 'New Review on Phantom Designer', message: 'Phantom Designer received a 5-star review: "My Figma workflow is 10x faster"' },
    { userId: forgeAI.id, type: 'SALE', title: 'New Sale!', message: 'Someone purchased DataForge. Earnings: $29.74 after platform fee.' },
  ];

  for (const notif of notificationsData) {
    await prisma.notification.create({ data: notif });
  }

  // ?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═
  // Summary
  // ?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═?�═

  console.log('');
  console.log('======================================');
  console.log('  Seed Complete');
  console.log('======================================');  console.log('');
  console.log('  Users:');
  console.log('    Admin:     admin@ogenti.app / admin123456');
  console.log('    Developer: nexus@ogenti.app / developer123');
  console.log('    Developer: arc@ogenti.app   / developer123');
  console.log('    Developer: forge@ogenti.app  / developer123');
  console.log('    User:      user@ogenti.app  / user123456');
  console.log('');
  console.log(`  ${agents.length} Agents created:`);
  for (const a of agents) {
    const price = a.price === 0 ? 'FREE' : `$${a.price}`;
    console.log(`    ${price.padEnd(8)} ${a.name} (${a.slug})`);
  }
  console.log('');
  console.log(`  ${reviewsData.length} Reviews created`);
  console.log(`  ${Math.min(5, purchasableAgents.length)} Purchases for demo user`);
  console.log(`  ${notificationsData.length} Notifications`);
  console.log('');
  console.log('======================================');
}

seed()
  .catch((e) => {
    console.error('Seeding failed:', e);
    process.exit(1);
  })
  .finally(async () => {
    await prisma.$disconnect();
  });
