# Universal Content Extractor

Transform any data source into distilled intelligence through a four-layer fractal architecture. Extract from APIs, JavaScript-rendered websites, or even Google Search results.

## Quick Start - One Command Demo

Extract any URL into a distilled intelligence brain - as simple as `curl`:

```bash
# Direct URL mode (simplest)
python src/main.py https://example.com

# Google Search results
python src/main.py "https://www.google.com/search?q=pre-synthesized+intelligence"

# Deep crawl with sub-pages
python src/main.py https://docs.quicksuite.ai --deep --depth 2

# Force browser mode for JavaScript-heavy pages
python src/main.py https://example.com --browser

# Custom output directory
python src/main.py https://example.com --out ./my-brains/
```

**Or use config files for advanced scenarios:**

```bash
# Config file mode (advanced)
python src/main.py --config examples/local_output_demo.yaml
python src/main.py --config examples/google_drive_l1_demo.yaml
```

### What Happens

1. Attaches to your existing Chrome session via CDP (if --browser flag)
2. Extracts content from the URL (or crawls sub-pages if --deep)
3. Distills content through the Distillation Engine
4. Applies 40/30/20/10 confidence scoring
5. Writes versioned .md brain to `./output/` (or custom --out directory)

## Architecture

The Universal Content Extractor implements a **Layer 0→1→2→3 fractal hierarchy** where each layer compounds intelligence from the layer below:

```
┌─────────────────────────────────────────────────────────────────┐
│ Layer 0: Raw Data Sources                                       │
│ (APIs, Websites, Documents, Google Search Results)              │
└────────────────────┬────────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────────┐
│ Layer 1: Source Brains                                          │
│ • Extraction Engine → Distillation Engine                       │
│ • Confidence Scorer (40/30/20/10 formula)                       │
│ • Quality Gate (threshold: 70)                                  │
│ Output: /brains/L1/{tenant_id}/{source_name}.md                 │
└────────────────────┬────────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────────┐
│ Layer 2: Role Brains                                            │
│ • Synthesizes multiple L1 brains                                │
│ • 90/70/30 weighted access model                                │
│ • Quality Gate (threshold: 80)                                  │
│ Output: /brains/L2/{tenant_id}/{role_name}.md                   │
└────────────────────┬────────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────────┐
│ Layer 3: Strategic Brains                                       │
│ • Synthesizes multiple L2 brains                                │
│ • Executive-level strategic intelligence                        │
│ • Quality Gate (threshold: 85)                                  │
│ Output: /brains/L3/{tenant_id}/{strategy_domain}.md             │
└─────────────────────────────────────────────────────────────────┘
```

Each layer applies:
- **Confidence Scoring** (40/30/20/10 formula: Data Consistency, Source Authority, Recency, Cross-Validation)
- **Quality Gates** with layer-specific thresholds
- **Multi-Tenant Isolation** with 90/70/30 graduated weighted access
- **Delta Detection** via SHA-256 content hashing
- **Deduplication** (85% similarity threshold)

All outputs are `.md` files with YAML frontmatter, stored in tenant-segregated paths.

## Core Components

1. **YAML Config Loader** - Parses and validates connector configurations
2. **API Connector** - Extracts content from REST/GraphQL endpoints with token/OAuth auth
3. **Browser Session Connector** - Attaches to existing Chrome/Firefox via CDP for JavaScript-rendered content
4. **Extraction Engine** - Retrieves raw content from data sources (separate from Distillation)
5. **Distillation Engine** - Transforms raw content into role-scoped intelligence (separate from Extraction)
6. **Confidence Scorer** - Calculates confidence using explicit 40/30/20/10 formula
7. **Deduplication Classifier** - Classifies content as NET-NEW, ENRICHED, or DUPLICATE (85% threshold)
8. **Delta State Manager** - Detects changes via SHA-256 hashing, not timestamps
9. **Quality Gate** - Validates content at layer transitions (PASS/PARTIAL/FAIL)
10. **Brain Writer** - Formats distilled intelligence as .md with YAML frontmatter
11. **Output Destination Connector** - Writes to local filesystem, Google Drive, S3, SharePoint, OneDrive, Confluence, Amazon Q, IDC, Webcrawler
12. **Multi-Tenant Access Controller** - Enforces isolation with 90/70/30 weighted access model
13. **Manifest Generator** - Tracks brain inventory per tenant

## Quick Start

### Installation

```bash
# Clone repository
git clone <repository-url>
cd UniversalContentExtractor

# Install dependencies
pip install -r requirements.txt

# Install Playwright browsers (for browser_session mode)
playwright install chromium firefox

# Install package (optional, for advanced usage)
pip install -e .
```

### Direct URL Mode (Simplest)

Extract any URL with smart defaults - no config file needed:

```bash
# Basic extraction
python src/main.py https://example.com

# Deep crawl (follow links)
python src/main.py https://docs.quicksuite.ai --deep --depth 2

# Force browser mode for JavaScript pages
python src/main.py https://example.com --browser

# Custom output directory
python src/main.py https://example.com --out ./my-brains/

# Google Search extraction
python src/main.py "https://www.google.com/search?q=ai" --browser --deep
```

**Smart Defaults Applied:**
- `connector_mode`: api (or browser_session if --browser flag)
- `output_destination`: local filesystem
- `output_path`: ./output/ (or custom via --out)
- `write_mode`: versioned
- `crawl_mode`: single (or deep if --deep flag)
- `layer_target`: 1

### Config File Mode (Advanced)

For complex scenarios, use YAML config files:

```bash
# Local testing (writes to ./output/brains/)
python src/main.py --config examples/local_output_demo.yaml

# Production (writes to Google Drive)
python src/main.py --config examples/google_drive_l1_demo.yaml

# Validate configuration without executing
python src/main.py --config examples/google_drive_l1_demo.yaml --dry-run
```

### Usage Examples

```bash
# Direct URL extraction
python src/main.py https://example.com

# Deep crawl with sub-pages
python src/main.py https://docs.quicksuite.ai --deep --depth 2

# Browser mode for JavaScript-heavy pages
python src/main.py https://example.com --browser

# Config file mode - Layer 1 (Source Brain)
python src/main.py --config examples/google_drive_l1_demo.yaml

# Config file mode - Layer 2 (Role Brain)
python src/main.py --config examples/google_drive_l2_role_brain.yaml

# Config file mode - Layer 3 (Strategic Brain)
python src/main.py --config examples/google_drive_l3_strategy_brain.yaml
```

## Example Configurations

### Google Search Extraction (Browser Session Mode)

Extract top 10 organic search results and distill into a Source Brain:

```yaml
# examples/google_drive_l1_demo.yaml
source_name: quicksuite-demo
connector_mode: browser_session
browser: chrome
target_url: "https://www.google.com/search?q=pre-synthesized+intelligence"
auth_method: none  # Uses existing Chrome session

# Deep Crawl Configuration
crawl_mode: deep
max_depth: 1
extract_links_by_type: organic_results  # Skip ads, nav, Google internal links
max_pages: 10
concurrent_crawl: true  # 3 pages in parallel (~15 seconds total)
max_concurrent: 3

extraction_rules:
  - type: css_selector
    selector: "body"
    extract: "text"

layer_target: 1
output_destination: google_drive
output_path: Brains/L1/demo-tenant
write_mode: versioned
tenant_id: demo-tenant-001
```

### API Mode Extraction

Extract from REST API endpoint:

```yaml
source_name: quicksuite-api
connector_mode: api
target_url: https://api.quicksuite.ai/data
auth_method: token
api_token: your-token-here
layer_target: 1
output_destination: local
output_path: ./output/brains/L1/demo-tenant
tenant_id: demo-tenant-001
```

### Layer 2: Role Brain

Synthesize multiple Layer 1 Source Brains into a role-scoped brain:

```yaml
# examples/google_drive_l2_role_brain.yaml
source_name: data-engineer-role
layer_target: 2
output_destination: google_drive
output_path: Brains/L2/demo-tenant
tenant_id: demo-tenant-001
```

### Layer 3: Strategic Brain

Synthesize multiple Layer 2 Role Brains into strategic intelligence:

```yaml
# examples/google_drive_l3_strategy_brain.yaml
source_name: data-platform-strategy
layer_target: 3
output_destination: google_drive
output_path: Brains/L3/demo-tenant
tenant_id: demo-tenant-001
```

## Connector Modes

### API Mode

Extract from REST/GraphQL endpoints:

```yaml
connector_mode: api
target_url: https://api.example.com/data
auth_method: token  # or oauth, none
api_token: your-token-here  # if auth_method: token
```

### Browser Session Mode

Attach to existing browser for JavaScript-rendered content:

```yaml
connector_mode: browser_session
target_url: https://example.com/page
browser: chrome  # or firefox
auth_method: none
```

Uses CDP/WebSocket to attach to existing browser profiles - never launches new browsers with hardcoded credentials.

## Output Destinations

Supported destinations:
- **local** - Local filesystem (no credentials needed)
- **google_drive** - Google Drive (OAuth2)
- **s3** - Amazon S3
- **sharepoint** - Microsoft SharePoint
- **onedrive** - Microsoft OneDrive
- **confluence** - Atlassian Confluence
- **amazon_q** - Amazon Q Knowledge Base
- **idc** - Identity-Defined Catalog
- **webcrawler** - Web Crawler Index

Write modes:
- **overwrite** - Replace existing file
- **append** - Append to existing file
- **versioned** - Create timestamped versions

### Switching from Local to Production

Change one line in your YAML config:

```yaml
# Local testing
output_destination: local
output_path: ./output/brains/L1/demo-tenant

# Production (Google Drive)
output_destination: google_drive
output_path: Brains/L1/demo-tenant
output_credentials: google_drive_oauth.json
```

Everything else (crawl, distillation, confidence scoring) stays identical.

## Testing

```bash
# Run all tests
pytest tests/

# Run with coverage
pytest tests/ --cov=src --cov-report=html

# Run specific test suite
pytest tests/unit/
pytest tests/integration/
```

## Patent Alignment

This implementation maintains strict alignment with patent requirements:

- ✅ Separate Extraction and Distillation Engines
- ✅ Four distinct pipeline stages (L0→L1→L2→L3)
- ✅ Explicit 40/30/20/10 confidence scoring formula
- ✅ .md format only for brain outputs
- ✅ Dual connector modes (API and browser_session)
- ✅ CDP/WebSocket browser attachment (no new launches)
- ✅ SHA-256 primary change detection
- ✅ 90/70/30 graduated weighted access model

## License

[License information]

## Contributing

[Contributing guidelines]
