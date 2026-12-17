# DeonticBench

> **Accepted to AAAI 2027, Main Technical Track.**

**DeonticBench** is a benchmark for evaluating LLMs on deontic reasoning over real-world legal and regulatory rules. Given the governing rules and the facts of a case, a model must derive the legally correct answer, either by writing an executable Prolog program (few-shot or zero-shot) or by answering directly in natural language. The benchmark has 1,942 tasks across four domains (U.S. federal tax, airline baggage policies, U.S. state housing law, and USCIS immigration appeals) in five datasets, and every case comes with a verified reference Prolog program.

<p align="center">
  🌐 <a href="https://guangyaodou.github.io/DeonticBench/"><b>Project Website</b></a> &nbsp;•&nbsp;
  📄 <a href="https://arxiv.org/abs/2604.04443"><b>Paper</b></a> &nbsp;•&nbsp;
  <a href="https://huggingface.co/datasets/gydou/DeonticBench"><img src="assets/hf-logo.png" alt="Hugging Face" height="18" align="absmiddle"> <b>Dataset</b></a>
</p>

## News

- **2026-12-16** — **DeonticBench v2.0** is released, together with our AAAI 2027 paper. Every case was re-audited for completeness and Prolog faithfulness: every reference program was rewritten or confirmed and checked with counterfactual tests, 112 cases that could not be made complete and faithful were removed, and USCIS-AAO is now a three-label task (Accepted / Dismissed / Remanded). **v2.0 is now the default** on GitHub and Hugging Face. The previous data remains available as [v1.0](#versions). Scores on v1.0 and v2.0 are not comparable.
- **2026-05-26** — (v1.0) Reference Prolog programs across all five datasets were audited and corrected.

<br>

<p align="center">
  <img src="assets/deontic_bench_main_plot.png" alt="DeonticBench overview" width="90%">
</p>

*Figure 1: Walkthrough of a DeonticBench instance in the symbolic setting. (1) Given the full problem context, the model performs deontic reasoning to identify and apply the relevant rules. (2) The LLM translates the problem into Prolog code. (3) The generated Prolog is executed by SWI-Prolog solver. The illustrated example is a 2017 tax-liability case.*

## Table of Contents

- [Versions](#versions)
- [Dataset](#-dataset)
- [Running Experiments](#running-experiments)
  - [1. Install dependencies](#1-install-dependencies)
  - [2. Choose a domain and split](#2-choose-a-domain-and-split)
  - [3. Prompting strategies](#3-prompting-strategies)
  - [4. Set your API key](#4-set-your-api-key)
  - [5. Run inference](#5-run-inference)
  - [6. Common options](#6-common-options)
  - [7. Output layout](#7-output-layout)
  - [8. Local models (vLLM)](#8-local-models-vllm)
  - [9. Running inference directly](#9-running-inference-directly)
- [Evaluating Results (Bootstrap CI)](#evaluating-results-bootstrap-ci)
- [Paper Settings](#paper-settings)
- [Training](#training)

---

## Versions

| Version | Status | Cases (whole) | USCIS-AAO labels | GitHub | Hugging Face |
|---|---|---:|---|---|---|
| **v2.0** | **current, default** | 1,942 | Accepted / Dismissed / Remanded | `main` (tag `v2.0`) | `main` (revision `v2.0`) |
| v1.0 | previous release | 6,232 | Accepted / Dismissed | tag `v1.0` | revision `v1.0` |

v2.0 is described in the AAAI 2027 paper ([arXiv v2](https://arxiv.org/abs/2604.04443v2)); v1.0 in the [earlier preprint](https://arxiv.org/abs/2604.04443v1).

New work should use **v2.0**. To reproduce or compare with earlier v1.0 results, use the v1.0 code and the v1.0 data together:

```bash
git checkout v1.0
python scripts/download_hf_data.py --revision v1.0 --force   # overwrites data/<domain>/*.json
```

```python
from datasets import load_dataset
ds = load_dataset("gydou/DeonticBench", "sara_numeric")                     # v2.0 (default)
ds_v1 = load_dataset("gydou/DeonticBench", "sara_numeric", revision="v1.0") # v1.0
```

Please state the version when you report results.

---

## 📊 Dataset

> [!WARNING]
> **The dataset was updated to v2.0 in December 2026.** v2.0 re-audits every case, changes the dataset sizes, and makes USCIS-AAO a three-label task, so **scores on v1.0 and v2.0 are not comparable**. v2.0 is now the default on GitHub and Hugging Face; v1.0 stays available (see **Loading v1.0** below and [Versions](#versions)). Please state the version when you report results.

**Dataset**: Available on [Hugging Face](https://huggingface.co/datasets/gydou/DeonticBench)

This repository ships only the **hard** and **smoke** splits under `data/`. To obtain the full **whole** split, download it from Hugging Face:

```bash
pip install datasets
python scripts/download_hf_data.py                              # all domains and splits (existing files are kept)
python scripts/download_hf_data.py --domains sara_numeric airline --splits hard whole
```

**Loading v1.0.** The previous release is kept as the `v1.0` revision on Hugging Face and the `v1.0` tag on GitHub. To load it with `datasets`, pass `revision="v1.0"`:

```python
from datasets import load_dataset
ds_v1 = load_dataset("gydou/DeonticBench", "sara_numeric", revision="v1.0")
```

To run the experiments on v1.0, use the v1.0 code and the v1.0 data together:

```bash
git checkout v1.0
python scripts/download_hf_data.py --revision v1.0 --force   # overwrites data/<domain>/*.json
```

This writes each split to `data/<domain>/<split>.json`, the same layout the experiment scripts expect. `whole.json` files are git-ignored (the USCIS-AAO whole split exceeds GitHub's file-size limit). SARA Numeric, SARA Binary, and Airline share one statute text per domain. The pipeline reads it from the statute files in `statutes/`, which ship with the repository; each statute directory includes a `benchmark_conventions` file that is appended last. On Hugging Face, the same text is also included in each record's `statutes` field.

The four domains are U.S. federal tax, airline baggage policies, U.S. state housing law, and U.S. immigration appeals. The tax domain, built on SARA, has **two datasets**: **SARA Numeric** asks for the tax owed, and **SARA Binary** asks whether a statute-grounded claim follows from the rules and case facts. Both share the same tax statutes. The other three domains have one dataset each.

Each dataset has three splits: **smoke** (5 cases for quick sanity checks), **hard** (the curated evaluation subset used in the paper), and **whole** (all released cases). The hard set is always a subset of whole.

| Dataset | Description | Label | Metric | Smoke | Hard | Whole |
|---|---|---|---|---:|---:|---:|
| **SARA Numeric** | U.S. federal tax: compute the tax owed under §1, §2, §63, §151, §152, ... | Integer (tax owed, $) | Accuracy (±$1) | 5 | 35 | 100 |
| **SARA Binary** | U.S. federal tax: does a claim grounded in one statute clause follow? | `0` / `1` | Macro-F1 | 5 | 30 | 276 |
| **Airline** | Airline baggage fee policies | Integer (total cost, $) | Accuracy (±$1) | 5 | 80 | 300 |
| **Housing** | U.S. state housing and eviction law | `"yes"` / `"no"` | Macro-F1 | 5 | 70 | 759 |
| **USCIS-AAO** | USCIS Administrative Appeals Office immigration appeals | `"Accepted"` / `"Dismissed"` / `"Remanded"` | Macro-F1 | 5 | 61 | 507 |

For an interactive exploration of the USCIS-AAO cases, see the [USCIS-AAO Stats Dashboard](https://deonticbench-annotations-314d9e7e9dc2.herokuapp.com/).

Each entry contains an `id`, a natural-language `question`, a ground-truth `label`, and a `reference_prolog` program encoding the applicable rules and case facts. SARA and Airline cases share the statutes in `statutes/`; Housing and USCIS-AAO cases carry their own case-specific `statutes` field. On Hugging Face every field is a string (e.g. `label: "68844"`); the pipeline accepts both forms.

### SARA Numeric / SARA Binary / Airline

```
id            : "tax_case_10"
text          : case narrative  ("Alice and Harold got married on Sep 3rd, 1992…")
question      : "How much tax does Alice have to pay in 2017?"
label         : 68844              ← integer $ for SARA Numeric / Airline; 0/1 for SARA Binary
reference_prolog : verified Prolog encoding rules + facts
(statutes are read from statutes/sara or statutes/airline)
```

### Housing

```
id            : "housing_9adc1ed4"
state         : "Michigan"
statutes      : case-specific statute excerpts  ("[1] MICH. COMP. LAWS § 554.615…")
question      : "Are eviction cases first heard in municipal court?"
label         : "yes"
reference_prolog : verified Prolog encoding rules + facts
```

### USCIS-AAO

```
id            : "uscis_0a58db51"
case_number   : AAO case number  ("APR302024_03C6101")
statutes      : retrieved statutes, regulations, and precedent headnotes cited in the decision
text          : facts-only case narrative (the AAO's own analysis is not included)
question      : "…determine the AAO's final disposition… Answer exactly one label: Accepted, Dismissed, or Remanded."
label         : "Remanded"
class         : "determinate" or "open_texture"
reference_prolog : verified Prolog encoding rules + facts
```

Each USCIS-AAO case is marked as **determinate** or **open-texture** in the `class` field. In a determinate case, the label follows from the supplied rules and facts. An open-texture case calls for a discretionary judgment, such as extreme hardship, national interest, or favorable discretion; its label is the AAO's decision, and the reference program encodes that judgment in rules marked `% JUDGMENT`. See the [open-texture cases paragraph in Appendix A.3](https://arxiv.org/html/2604.04443v2#A1.SS3.SSS0.Px4) of the paper for the definitions and counts. We recommend reporting results on the two classes separately as well as overall.

---

## Running Experiments

DeonticBench ships with an inference pipeline for **OpenAI**, **OpenRouter**, **Together AI**, and locally served models (**vLLM**). The provider scripts in `experiments/` share the same interface.

### 1. Install dependencies

```bash
conda create -n deonticbench python=3.10 -y
conda activate deonticbench
pip install -r requirements.txt
```

SWI-Prolog must also be installed and available as `swipl` on your `PATH`. See the [official website](https://www.swi-prolog.org/) for installation instructions.

### 2. Choose a domain and split

| `DOMAIN` value | Dataset |
|---|---|
| `sara_numeric` | SARA Numeric (U.S. federal tax, tax owed; 35 hard cases) |
| `sara_binary` | SARA Binary (U.S. federal tax, entailment; 30 hard cases) |
| `airline` | Airline baggage fees (80 hard cases) |
| `housing` | Housing/eviction law (70 hard cases) |
| `uscis` | USCIS-AAO immigration appeals (61 hard cases) |

Use `SPLIT` to select the evaluation split:

| `SPLIT` value | Description |
|---|---|
| `smoke` | 5 cases per domain — fast sanity check |
| `hard` | Curated evaluation subset used in the paper (default) |
| `whole` | All released cases (download from Hugging Face first) |

### 3. Prompting strategies

The pipeline supports three prompting strategies (see [Prompting Strategies](https://arxiv.org/html/2604.04443v2#Sx3.SSx1) in the paper, and [Appendix E](https://arxiv.org/html/2604.04443v2#A5) for the templates):

| Strategy (`MODES` value) | CLI task | Description |
|---|---|---|
| `few-shot` | `prolog` | LLM is given the statute text and worked Prolog examples (two for Airline, one for the other datasets, none from a hard split), then writes Prolog for the new case |
| `zero-shot` | `standalone` | LLM writes Prolog with only the statute text — no examples |
| `direct` | `direct` | LLM answers the question in natural language (no Prolog) |

Pass one or more modes as a space- or comma-separated list (default: all three):
```bash
MODES="few-shot"                  # single mode
MODES="few-shot zero-shot"        # two modes, space-separated
MODES="few-shot,zero-shot,direct" # all three, comma-separated
```

### 4. Set your API key

Export your API key before running (e.g., add to `~/.bashrc` or `~/.zshrc`):

```bash
export OPENAI_API_KEY=...        # for run_openai.sh
export OPENROUTER_API_KEY=...    # for run_openrouter.sh
export TOGETHER_API_KEY=...      # for run_together.sh
```

Alternatively, pass the key inline on the command line, e.g. `OPENAI_API_KEY=... bash experiments/run_openai.sh`.

### 5. Run inference

Specify `MODELS` to choose which model(s) to evaluate, and `MODES` to select which prompting strategies to run (see section 3).

#### Models by provider

The tables list the models evaluated in the paper; any model name accepted by the provider works. See [Paper Settings](#paper-settings) for the generation settings used in the paper.

**OpenAI** (`experiments/run_openai.sh`) — pass any model name accepted by the OpenAI API:

| Model | Type |
|---|---|
| `gpt-5.6-terra` | Reasoning |
| `gpt-6-luna` | Reasoning |
| `gpt-5.3-codex` | Reasoning (code) |

Reasoning models automatically receive the `reasoning_effort` parameter and have `temperature` suppressed. Override effort with `REASONING_EFFORT=low|medium|high` (default: `medium`).

**OpenRouter** (`experiments/run_openrouter.sh`) — use the `owner/model` format from [openrouter.ai/models](https://openrouter.ai/models):

| Model | Type |
|---|---|
| `anthropic/claude-opus-5` | Reasoning |
| `anthropic/claude-sonnet-4.6` | Reasoning |
| `google/gemini-3.8-flash` | Reasoning |
| `amazon/ergo-1.0` | Reasoning |
| `qwen/qwen3.6-35b-a3b` | Reasoning |
| `qwen/qwen3-coder-next` | Standard (code) |

> **Note**: OpenRouter has a known `n > 1` bug. The pipeline automatically works around this by looping `n=1` calls.

**Together AI** (`experiments/run_together.sh`) — use the model ID from [api.together.ai/models](https://api.together.ai/models):

| Model | Type |
|---|---|
| `moonshotai/Kimi-K3` | Reasoning |
| `zai-org/GLM-5.2` | Reasoning |
| `deepseek-ai/DeepSeek-V4.1-Flash-1017` | Reasoning |

Thinking/reasoning models automatically receive `reasoning_effort`. Use `REASONING_EFFORT=none` for no thinking effort.

> **Note**: Together AI does not support `n > 1`. The pipeline automatically loops `n=1` calls.

#### Configuring models: `model_config.yaml`

`model_config.yaml` at the repo root is the single place to register new models and tune their API parameters. It has two sections:

```yaml
# Models that receive `reasoning_effort` and have temperature suppressed.
# Add any model that accepts this parameter here.
reasoning_models:
  - o3-2025-04-16
  - gpt-5.1-2025-11-13
  - moonshotai/kimi-k2-thinking
  # ... add more as needed

# Per-model API parameter overrides.
# Supported keys: temperature, top_p, max_tokens, top_k, min_p, repetition_penalty
# Omit a key to use the provider/script default.
model_params:
  Qwen/Qwen3-235B-A22B-Instruct-2507-tput:
    temperature: 0.7
    top_p: 0.8
    max_tokens: 32768
  moonshotai/kimi-k2-thinking:
    temperature: 0.6
    top_p: 0.95
```

**When to add a model to `reasoning_models`**: if calling the model with a `reasoning_effort` field (e.g. `"reasoning_effort": "medium"`) is valid for that API. Standard chat models will receive an API error if this field is sent unexpectedly.

**When to add a model to `model_params`**: if the model requires non-default sampling parameters — for example, Qwen3 instruct models recommend `temperature=0.7, top_p=0.8`, while thinking models use `temperature=0.6, top_p=0.95`.

**Example — adding a new thinking model on OpenRouter**:
```yaml
reasoning_models:
  - provider/my-new-thinking-model

model_params:
  provider/my-new-thinking-model:
    temperature: 0.6
    top_p: 0.95
    max_tokens: 32768
```

No code changes are needed — the pipeline reads `model_config.yaml` at runtime.

#### Quick start

```bash
# OpenAI — o3, all modes, sara_numeric
DOMAINS=sara_numeric MODES="few-shot zero-shot direct" bash experiments/run_openai.sh

# OpenRouter — Claude + Gemini, all modes, airline
DOMAINS=airline MODES="few-shot zero-shot direct" bash experiments/run_openrouter.sh

# Together AI — Qwen3, all modes, uscis
DOMAINS=uscis MODES="few-shot zero-shot direct" bash experiments/run_together.sh
```

### 6. Common options

All three scripts accept the same environment variables:

| Variable | Default | Description |
|---|---|---|
| `DOMAINS` | `sara_numeric` | Dataset(s) to run, space-separated (see table above); `DOMAIN` also works |
| `SPLIT` | `hard` | JSON split to use: `smoke` (5 cases), `hard`, or `whole` |
| `MODELS` | Provider-specific default | Space-separated model name(s) |
| `MODES` | `few-shot zero-shot direct` | Subset of modes to run (comma or space separated) |
| `NUM_GENERATIONS` | `2` | Independent generations per case |
| `NUM_EXEMPLARS` | `1` for Housing | Housing only: `1` or `2` few-shot exemplars. The other datasets always use their fixed exemplars (two for Airline, one otherwise) |
| `OUTPUT_DIR` | `outputs/` | Root directory for all outputs |
| `SWIPL_TIMEOUT` | `10` | Per-case SWI-Prolog timeout in seconds |
| `REASONING_EFFORT` | `medium` | Reasoning effort for thinking models: `low`, `medium`, `high` (ignored for non-thinking models) |
| `PYTHON` | `python` | Python executable |

**Examples**

Run multiple modes together (space- or comma-separated):
```bash
DOMAIN=sara_numeric MODES="few-shot zero-shot" bash experiments/run_openai.sh
DOMAIN=sara_numeric MODES="few-shot,zero-shot,direct" bash experiments/run_openai.sh
```

Run only few-shot mode on airline with two specific models:
```bash
DOMAIN=airline \
MODES=few-shot \
MODELS="o3-2025-04-16 gpt-4.1-2025-04-14" \
bash experiments/run_openai.sh
```

`SPLIT` defaults to `hard`. To evaluate both splits, run the script twice — each run gets its own timestamped output directory so outputs won't collide:
```bash
# Hard split (default)
DOMAIN=airline MODES=few-shot MODELS="o3-2025-04-16 gpt-4.1-2025-04-14" \
bash experiments/run_openai.sh

# Whole split
DOMAIN=airline SPLIT=whole MODES=few-shot MODELS="o3-2025-04-16 gpt-4.1-2025-04-14" \
bash experiments/run_openai.sh
```

`REASONING_EFFORT` applies to all models in a run. To mix reasoning efforts across models, run them separately:
```bash
# o3 with high reasoning effort
DOMAIN=airline MODES=few-shot MODELS="o3-2025-04-16" REASONING_EFFORT=high \
bash experiments/run_openai.sh

# gpt-4.1 (non-reasoning model; REASONING_EFFORT is ignored)
DOMAIN=airline MODES=few-shot MODELS="gpt-4.1-2025-04-14" \
bash experiments/run_openai.sh
```

Run housing with a Together AI open-source model, direct mode only:
```bash
DOMAIN=housing \
MODES=direct \
MODELS="Qwen/Qwen3-235B-A22B-Instruct-2507-tput" \
bash experiments/run_together.sh
```

### 7. Output layout

Outputs use a stable, timestampless layout so multiple runs accumulate in the same directory and evaluation scripts can use fixed paths:

```
outputs/
└── <domain>/
    ├── few_shot/<provider>/<model>/prolog.json            # Raw LLM generations
    ├── zero_shot/<provider>/<model>/standalone_prolog.json
    ├── direct/<provider>/<model>/source.json
    ├── processed_prolog/
    │   ├── few_shot/<model>/                              # Extracted .pl files
    │   └── zero_shot/<model>/
    └── swipl/
        ├── few_shot/<model>-fewshot.txt                   # SWI-Prolog stdout + scores
        └── zero_shot/<model>-zeroshot.txt
```

The `.txt` files in `swipl/` contain the Prolog interpreter output for each case and are the primary input for scoring. Re-running a model overwrites its outputs in place.

### 8. Local models (vLLM)

To run inference with locally-served models, use the two scripts in `experiments/`.

> **Note:** `experiments/start_vllm_server.sh` is provided as an example for serving a model with vLLM. It is pre-configured for our cluster (partition, log paths, etc.) — feel free to adapt it to your own setup.

#### Step 1 — Start the vLLM server

**Interactive:**
```bash
MODEL=/path/to/my-model bash experiments/start_vllm_server.sh

# Or with a HuggingFace ID
MODEL=Qwen/Qwen2.5-32B-Instruct bash experiments/start_vllm_server.sh
```

**SLURM** (submit from `DeonticBench/`):

Once submitted, check the job log for the node hostname — you'll need it for Step 2.

```bash
MODEL=Qwen/Qwen2.5-32B-Instruct sbatch experiments/start_vllm_server.sh
```

Key environment variables for the server:

| Variable | Default | Description |
|---|---|---|
| `MODEL` | *(required)* | Path to model weights or HuggingFace ID |
| `PORT` | `9009` | Port to bind the vLLM server |
| `TP` | auto | Tensor-parallel degree (auto-detected from `CUDA_VISIBLE_DEVICES`) |
| `DTYPE` | `bfloat16` | Model dtype |
| `MAX_TOKENS` | `32768` | Maximum context length |
| `GPU_UTIL` | `0.94` | GPU memory utilization fraction |
| `VLLM_API_KEY` | *(none)* | Optional API key clients must send |
| `CACHE_DIR` | `~/.cache/huggingface/hub` | HuggingFace model cache |
| `HF_TOKEN` | *(none)* | HuggingFace token for gated models |
| `CONDA_ENV` | *(none)* | Conda environment to activate before launching (optional) |

For Qwen models, YaRN RoPE long-context scaling is enabled automatically when `MAX_TOKENS` exceeds 32 768.

#### Step 2 — Run inference

Once the server is up:

```bash
DOMAINS=sara_numeric \
MODES="few-shot zero-shot direct" \
VLLM_API_BASE_URL=http://localhost:9009/v1 \
MODELS=/path/to/my-model \
bash experiments/run_vllm.sh
```

`VLLM_API_BASE_URL` and `MODELS` are required. All other options (`DOMAINS`, `SPLIT`, `MODES`, `NUM_GENERATIONS`, `REASONING_EFFORT`, etc.) work exactly as with the API scripts. `NUM_GENERATIONS` defaults to `4` for local models.

The script checks that the server is reachable and that every model in `MODELS` is actually being served before starting inference.

---

### 9. Running inference directly

You can also invoke the inference script directly for full control. Run all commands from the repository root:

```bash
python scripts/generate_e2e.py \
  --dataset      sara_numeric \
  --cases-path   data/sara_numeric/hard.json \
  --statutes-path statutes/sara \
  --output-path  outputs/my_run/sara_numeric/few_shot/openai/o3-2025-04-16 \
  --api-base-url https://api.openai.com/v1/ \
  --api-key      $OPENAI_API_KEY \
  --model-name   o3-2025-04-16 \
  --task         prolog \
  --num-generations 2
```

Then extract and execute the Prolog:
```bash
python scripts/process_generated_prolog.py \
  --dataset    sara_numeric \
  --llm-output outputs/my_run/sara_numeric/few_shot/openai/o3-2025-04-16/prolog.json \
  --save-dir   outputs/my_run/sara_numeric/processed_prolog/few_shot/o3-2025-04-16

TIMEOUT_DURATION=10 bash scripts/run_swipl.sh \
  outputs/my_run/sara_numeric/processed_prolog/few_shot/o3-2025-04-16 \
  > outputs/my_run/sara_numeric/swipl/few_shot/o3-fewshot.txt
```

Domains without static statutes (`housing`, `uscis`) omit `--statutes-path`.

---

## Evaluating Results (Bootstrap CI)

After running inference and Prolog execution, use `scripts/bootstrap_outputs.py` to compute bootstrapped scores with 95% confidence intervals, abstention rate, and wrong rate for every completed run.

```bash
# Evaluate all domains and modes discovered under outputs/
python scripts/bootstrap_outputs.py

# Evaluate specific domains or modes
python scripts/bootstrap_outputs.py --domains airline sara_numeric
python scripts/bootstrap_outputs.py --modes few_shot direct

# Read runs from another directory and write CSVs to a custom directory
python scripts/bootstrap_outputs.py --outputs-dir outputs/my_run --output my_results/

# Runs made on another split (gold labels are read from data/<domain>/<split>.json)
python scripts/bootstrap_outputs.py --split smoke
```

The script auto-discovers completed runs and writes one CSV per `(domain, mode)` pair to `bootstrap_results/<domain>/<mode>_bootstrap.csv`.

**Metrics:** SARA Numeric and Airline use accuracy with a ±$1 tolerance. SARA Binary, Housing, and USCIS-AAO use macro-F1 (accuracy is reported as well).

**Bootstrap procedure:** For each of 1,000 replicates, cases are resampled with replacement and one generation is picked uniformly at random per case. Scores are reported as the mean with a 95% CI (2.5/97.5 percentiles).

**Abstention:** A generation abstains if its Prolog output is empty, erroneous, or timed out (Prolog modes), or if the free-text answer cannot be parsed to the expected label type (direct mode).

---

## Paper Settings

The paper's results use the **hard** split of v2.0 with the following settings:

| Setting | Value |
|---|---|
| Generations per case | `NUM_GENERATIONS=2` |
| Reasoning effort | `REASONING_EFFORT=medium` (`high` for GLM-5.2) |
| Output cap | 65,536 tokens (`export DEONTIC_MAX_TOKENS=65536`) |
| Few-shot exemplars | default (two for Airline, one for the other datasets) |

Scores are then computed with `scripts/bootstrap_outputs.py` as described above.

**Prompt version.** By default the pipeline uses the released prompts, as listed in the paper's prompt appendix. The paper's reported results were generated with a slightly earlier version of the Prolog prompts: without the "Keep the program concise…" instruction, and with an earlier USCIS-AAO instruction block and worked example. Direct-answer prompts, the SARA, Airline, and Housing exemplars, the data, and scoring are identical. To reproduce the reported runs exactly, set:

```bash
export DEONTIC_PROMPT=paper-runs
```

---

## Training

We fine-tune models using three methods. Full training configurations are provided in the appendix of the paper.

- **SFT and DPO** — trained with [LlamaFactory](https://github.com/hiyouga/LlamaFactory).
- **Dr.GRPO** — trained with [verl](https://github.com/verl-project/verl).

---

## Citation

If you use DeonticBench in your research, please cite:

```bibtex
@article{dou2026deonticbench,
  title={DeonticBench: A Benchmark for Reasoning over Rules},
  author={Dou, Guangyao and Brena, Luis and Deo, Akhil and Jurayj, William and Zhang, Jingyu and Blair-Stanek, Andrew and Holzenberger, Nils and Van Durme, Benjamin},
  journal={arXiv preprint arXiv:2604.04443},
  year={2026}
}
```
