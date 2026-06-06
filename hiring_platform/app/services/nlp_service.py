import os
import re
import pdfplumber
import docx
import spacy
from spacy.matcher import PhraseMatcher
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# Rich vocabulary of 500+ tech terms
TECH_VOCABULARY = [
    # Languages
    "python", "javascript", "typescript", "java", "c#", "c++", "c", "ruby", "go", "rust", 
    "php", "swift", "kotlin", "scala", "r", "perl", "matlab", "fortran", "cobol", "haskell", 
    "clojure", "erlang", "lisp", "f#", "shell", "bash", "powershell", "html", "css", "sql", 
    "nosql", "graphql", "xml", "json", "yaml", "protobuf", "avro", "thrift", "dart", "solidity",
    "assembly", "julia", "lua", "delphi", "groovy", "apex", "pl/sql", "t-sql", "objective-c",
    "fsharp", "csharp", "cpp", "golang", "rustlang", "html5", "css3",
    
    # Frontend Frameworks & Libraries
    "react", "react.js", "reactjs", "angular", "angularjs", "vue", "vue.js", "vuejs", 
    "svelte", "sveltekit", "solidjs", "qwik", "preact", "alpinejs", "ember", "ember.js", 
    "backbone", "backbone.js", "jquery", "polymer", "stenciljs", "nextjs", "next.js", 
    "nuxtjs", "nuxt.js", "gatsby", "astro", "remix", "jekyll", "hugo", "eleventy", "vite",
    "webpack", "babel", "gulp", "grunt", "parcel", "rollup", "esbuild", "tailwind", "tailwindcss",
    "bootstrap", "bulma", "foundation", "material-ui", "mui", "antd", "ant-design", "chakra-ui",
    "daisyui", "shadcn", "sass", "scss", "less", "stylus", "postcss", "webgl", "three.js", "threejs",
    "d3", "d3.js", "chart.js", "chartjs", "highcharts", "leaflet", "mapbox",
    
    # Backend Frameworks & Libraries
    "django", "flask", "fastapi", "pyramid", "bottle", "tornado", "sanic", "express", 
    "expressjs", "nestjs", "koa", "hapi", "meteor", "feathersjs", "sailsjs", "loopback", 
    "spring", "spring boot", "springboot", "play", "play framework", "grails", "hibernate", 
    "asp.net", "asp.net core", "dotnet", "nancy", "ruby on rails", "rails", "sinatra", 
    "hanami", "laravel", "symfony", "codeigniter", "yii", "zend", "phalcon", "cakephp", 
    "slim", "gin", "echo", "fiber", "beego", "revel", "axum", "actix", "actix-web", "rocket", 
    "warp", "phoenix", "elixir", "laravel", "django rest framework", "drf", "celery", "redis", 
    "rabbitmq", "kafka", "activemq", "zeromq", "bullmq", "rq", "gevent", "asyncio",
    
    # Databases & Caching
    "postgresql", "postgres", "mysql", "sqlite", "mariadb", "oracle", "sql server", "db2", 
    "cockroachdb", "yugabyte", "timescaledb", "mongodb", "mongo", "couchdb", "couchbase", 
    "rethinkdb", "documentdb", "redis", "memcached", "dynamodb", "cassandra", "scylladb", 
    "hbase", "bigtable", "accumulo", "neo4j", "tigergraph", "janusgraph", "arangodb", 
    "orientdb", "elasticsearch", "solr", "opensearch", "sphinx", "clickhouse", "druid", 
    "pinot", "influxdb", "prometheus", "timescale", "firebase", "firestore", "supabase", 
    "pocketbase", "realm", "h2", "derby", "teradata", "redshift", "bigquery", "snowflake",
    "databricks", "greenplum",
    
    # Cloud & Infrastructure / DevOps
    "aws", "amazon web services", "gcp", "google cloud", "google cloud platform", "azure", 
    "microsoft azure", "heroku", "digitalocean", "vercel", "netlify", "render", "cloudflare", 
    "openstack", "linode", "docker", "podman", "lxc", "lxd", "kubernetes", "k8s", "openshift", 
    "nomad", "rancher", "helm", "kustomize", "terraform", "ansible", "chef", "puppet", 
    "saltstack", "cloudformation", "pulumi", "vagrant", "packer", "jenkins", "gitlab ci", 
    "github actions", "circleci", "travis ci", "bamboo", "teamcity", "azure devops", "argocd", 
    "fluxcd", "spinnaker", "nginx", "apache", "caddy", "traefik", "envoy", "haproxy", 
    "istio", "linkerd", "consul", "vault", "boundary", "waypoint", "terraform cloud",
    
    # Testing & QA
    "pytest", "unittest", "mock", "jasmine", "mocha", "jest", "cypress", "selenium", 
    "playwright", "puppeteer", "junit", "testng", "mockito", "nunit", "xunit", "specflow", 
    "phpunit", "rspec", "capybara", "karma", "enzyme", "testing library", "postman", 
    "soapui", "jmeter", "k6", "locust", "artillery",
    
    # AI & Machine Learning / Data Science
    "tensorflow", "keras", "pytorch", "jax", "scikit-learn", "sklearn", "pandas", "numpy", 
    "scipy", "matplotlib", "seaborn", "plotly", "bokeh", "dash", "streamlit", "gradio", 
    "xgboost", "lightgbm", "catboost", "huggingface", "spacy", "nltk", "gensim", "opencv", 
    "librosa", "pil", "pillow", "langchain", "llamaindex", "weights & biases", "wandb", 
    "mlflow", "dvc", "apache spark", "spark", "hadoop", "hive", "pig", "flink", "airflow", 
    "prefect", "luigi", "dagster", "ray", "dask", "singularity", "tensorboard", "sagemaker", 
    "vertex ai", "azure ml", "onnx", "tensorrt", "deep learning", "machine learning", "nlp", 
    "computer vision", "reinforcement learning", "neural networks", "llm", "large language models",
    "gpt", "bert", "transformers", "vector databases", "chromadb", "pinecone", "weaviate", 
    "milvus", "qdrant", "faiss",
    
    # Networking & Security
    "tcp/ip", "dns", "http", "https", "http/2", "http/3", "websocket", "webrtc", "grpc", 
    "ssh", "ssl", "tls", "oauth", "oauth2", "jwt", "saml", "openid", "ldap", "active directory", 
    "firewall", "vpn", "ipsec", "wireshark", "nmap", "metasploit", "snort", "owasp", 
    "penetration testing", "cryptography", "aes", "rsa", "ecc", "pki", "iam", "kms", 
    "okta", "auth0", "keycloak", "shibboleth",
    
    # Concepts, Methodologies & Architecture
    "git", "github", "gitlab", "bitbucket", "svn", "mercurial", "rest", "restful", "soap", 
    "microservices", "serverless", "event-driven", "ddd", "domain-driven design", "oop", 
    "object-oriented programming", "functional programming", "reactive programming", "mvc", 
    "mvvm", "solid principles", "dry principle", "kiss principle", "yagni", "clean architecture",
    "monolithic architecture", "ci/cd", "continuous integration", "continuous deployment", 
    "agile", "scrum", "kanban", "xp", "extreme programming", "tdd", "test-driven development", 
    "bdd", "behavior-driven development", "devsecops", "sre", "site reliability engineering", 
    "system design", "data structures", "algorithms", "design patterns", "microfrontends", 
    "api gateway", "service mesh", "load balancing", "horizontal scaling", "vertical scaling", 
    "caching", "cdn", "dns", "virtualization", "server clustering", "database sharding", 
    "read replication", "event sourcing", "cqrs", "message queues",
    
    # Tools, Platforms & Other Skills
    "jira", "confluence", "trello", "asana", "slack", "notion", "figma", "sketch", "adobe xd", 
    "photoshop", "illustrator", "visual studio code", "vscode", "intellij", "pycharm", "webstorm", 
    "eclipse", "netbeans", "xcode", "android studio", "vim", "emacs", "sublime text", "linux", 
    "unix", "ubuntu", "debian", "centos", "redhat", "fedora", "alpine", "macos", "windows", 
    "salesforce", "sap", "shopify", "wordpress", "drupal", "joomla", "magento", "webflow", 
    "amplitude", "mixpanel", "google analytics", "segment", "optimizely", "hotjar",
    "docker-compose", "kubernetes helm", "gitflow", "semantic versioning", "npm", "yarn", 
    "pnpm", "pip", "poetry", "pipenv", "conda", "maven", "gradle", "sbt", "composer", 
    "cargo", "nuget", "homebrew", "chocolatey", "apt", "yum", "dnf", "pacman",
]

# Initialize spaCy and matcher with fallback protection
nlp = None
matcher = None

try:
    nlp = spacy.load("en_core_web_sm")
    matcher = PhraseMatcher(nlp.vocab, attr="LOWER")
    patterns = [nlp.make_doc(text) for text in TECH_VOCABULARY]
    matcher.add("TECH_SKILLS", patterns)
    print("spaCy model and PhraseMatcher initialized successfully.")
except Exception as e:
    print(f"Warning: Failed to load spaCy model 'en_core_web_sm'. Fallback to Regex skill extraction. Reason: {e}")

def extract_text(file_path):
    """
    Extracts plain text from PDF or DOCX file.
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")
        
    _, ext = os.path.splitext(file_path.lower())
    extracted_text = ""
    
    try:
        if ext == '.pdf':
            with pdfplumber.open(file_path) as pdf:
                pages_text = []
                for page in pdf.pages:
                    text = page.extract_text()
                    if text:
                        pages_text.append(text)
                extracted_text = "\n".join(pages_text)
        elif ext in ['.docx', '.doc']:
            doc = docx.Document(file_path)
            paragraphs = [p.text for p in doc.paragraphs]
            tables_text = []
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        tables_text.append(cell.text)
            extracted_text = "\n".join(paragraphs + tables_text)
        else:
            # Fallback to direct reading as text
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                extracted_text = f.read()
    except Exception as e:
        print(f"Error extracting text from {file_path}: {e}")
        raise e
        
    return extracted_text

def extract_skills(text):
    """
    Extracts matched skills from text based on 500+ tech terms vocabulary.
    Uses PhraseMatcher if spaCy is loaded, else uses word-boundary regexes.
    """
    if not text:
        return []
        
    matched_skills = set()
    
    # 1. Use spaCy PhraseMatcher if available
    if nlp and matcher:
        try:
            doc = nlp(text)
            matches = matcher(doc)
            for match_id, start, end in matches:
                span = doc[start:end]
                # Normalize skill using its matching representation from TECH_VOCABULARY
                matched_skills.add(span.text.lower())
        except Exception as e:
            print(f"Error in spaCy PhraseMatcher execution: {e}. Falling back to Regex.")
            nlp_fallback = True
        else:
            nlp_fallback = False
    else:
        nlp_fallback = True
        
    # 2. Regex word-boundary fallback
    if nlp_fallback:
        # Search for occurrences using regex word boundaries to avoid false substrings (e.g. "go" matching in "government")
        # For special characters in skills like c++, c#, .net, express.js, we escape them
        for tech in TECH_VOCABULARY:
            # Escape tech term for regex, but handle word boundaries properly for words with trailing/leading special characters
            escaped_tech = re.escape(tech)
            # If the tech term has special symbols at start or end, handle word boundaries carefully
            pattern_str = rf"\b{escaped_tech}\b"
            if tech.endswith('+') or tech.endswith('#'):
                # standard word boundary won't match after '+' or '#' because they are non-word characters
                pattern_str = rf"\b{re.escape(tech)}(?!\w)"
            if tech.startswith('.'):
                pattern_str = rf"(?<!\w){re.escape(tech)}\b"
                
            if re.search(pattern_str, text, re.IGNORECASE):
                matched_skills.add(tech)
                
    # Normalize casings to match how they are styled in TECH_VOCABULARY
    result_skills = []
    vocab_map = {tech.lower(): tech for tech in TECH_VOCABULARY}
    for skill in matched_skills:
        if skill in vocab_map:
            result_skills.append(vocab_map[skill])
            
    return sorted(list(set(result_skills)))

def score_resume(candidate_skills, required_skills):
    """
    Computes a match score from 0-100 based on TF-IDF Cosine Similarity.
    Falls back to Jaccard similarity if TF-IDF calculation fails.
    """
    if not required_skills:
        return 100.0
    if not candidate_skills:
        return 0.0
        
    # Standardize to lower case for comparison
    cand_list = [c.lower() for c in candidate_skills]
    req_list = [r.lower() for r in required_skills]
    
    cand_str = " ".join(cand_list)
    req_str = " ".join(req_list)
    
    try:
        vectorizer = TfidfVectorizer(token_pattern=r'(?u)\b\w+\b') # include single letter words like 'c'
        tfidf = vectorizer.fit_transform([cand_str, req_str])
        similarity = cosine_similarity(tfidf[0:1], tfidf[1:2])[0][0]
        score = float(similarity * 100)
        # Cap score between 0 and 100
        return round(max(0.0, min(100.0, score)), 2)
    except Exception as e:
        print(f"TF-IDF cosine similarity failed: {e}. Using Jaccard fallback.")
        # Jaccard similarity fallback
        cand_set = set(cand_list)
        req_set = set(req_list)
        intersection = cand_set.intersection(req_set)
        union = cand_set.union(req_set)
        if not union:
            return 0.0
        # Wait, if candidate has all required skills, their score should be high.
        # Simple percentage of required skills matched is better than pure Jaccard (since Jaccard penalizes extra candidate skills).
        # We will use match ratio = (matched required skills / total required skills) * 100
        match_ratio = (len(intersection) / len(req_set)) * 100
        return round(match_ratio, 2)
