# License audit (W01)

- **Date:** 2026-11-09. **Owner:** solo owner (D05). **Status:** Reviewed by agent from authoritative metadata; owner/advisor sign-off pending.
- **Policy (D02, plan §3.1/§4):** every REQUIRED runtime component and model weight must be open-source / openly licensed (OSI-approved or equivalent permissive). Non-commercial (e.g. CC-BY-NC) checkpoints are forbidden.
- **Method:** Hugging Face Hub model API (`https://huggingface.co/api/models/<id>`) and pinned raw files; PyPI JSON API (`https://pypi.org/pypi/<pkg>/json`: `license_expression` / `license` / classifiers). Post-install metadata check of the actual environment is in §4.
- **Not legal advice.** Metadata can be wrong; re-verify before any public release (plan §4.1).

## 1. Model checkpoints

| Item | Exact ID / revision | License (source) | Verdict |
|---|---|---|---|
| GLiNER checkpoint | `urchade/gliner_multi-v2.1` @ `443d26d654e0324125a96bebd8e796c14ff2efe6` (lastModified 2025-12-08) | `apache-2.0` (HF tag `license:apache-2.0` and model-card `cardData.license`); not gated, not private | **APPROVED** |
| Weights file | `model.safetensors`, 1,155,830,112 bytes, SHA-256 `2100142f31627531497850659dcb3821c99d5e71c08a8e01a98e4b11ef32a199` (HF `X-Linked-ETag`) | same | **APPROVED**; use safetensors only, never `pytorch_model.bin` (pickle) |
| Base encoder (named in `gliner_config.json` → `"model_name": "microsoft/mdeberta-v3-base"`) | `microsoft/mdeberta-v3-base` @ `a0484667b22365f84929a935b5e50a51f71f159d` | `mit` (HF tag + card) | **APPROVED** (config/tokenizer files may be fetched by the loader) |
| Forbidden | `urchade/gliner_multi` (older) | CC-BY-NC-4.0 per plan §4 | **FORBIDDEN** — never load |

URLs: https://huggingface.co/urchade/gliner_multi-v2.1 · https://huggingface.co/microsoft/mdeberta-v3-base · https://github.com/urchade/GLiNER

## 2. Python packages for W04 (GLiNER CPU)

| Package | Pinned version | License (PyPI) | Notes |
|---|---|---|---|
| gliner | 0.2.30 | Apache-2.0 | requires `torch>=2.0.0`, `transformers>=4.51.3,<5.23.0`, `huggingface_hub>=0.21.4`, numpy, packaging, safetensors, tqdm, sentencepiece; py>=3.10 |
| torch | 2.15.0 (`cp312-win_amd64` wheel exists; PyPI Windows wheel is CPU-only) | Apache-2.0 AND Apache-2.0 WITH LLVM-exception AND BSD-2-Clause AND BSD-3-Clause AND BSL-1.0 AND ISC AND MIT AND Zlib | see concern C1 |
| transformers | 5.22.2 | Apache 2.0 | within gliner's `<5.23.0` bound |
| huggingface-hub | resolved by pip (latest 2.4.0) | Apache-2.0 | sends usage telemetry unless disabled → concern C2 |
| tokenizers | resolved (latest 0.23.3) | Apache-2.0 (classifier) | |
| safetensors | resolved (latest 0.8.0) | Apache-2.0 (classifier) | |
| sentencepiece | resolved (latest 0.2.3) | Apache-2.0 | |
| numpy | resolved (latest 2.5.4) | BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 | |
| tqdm | resolved (latest 4.70.1) | MPL-2.0 AND MIT | MPL-2.0 is OSI weak copyleft; unmodified use is fine |
| packaging / regex / PyYAML | resolved | Apache-2.0 OR BSD-2-Clause / Apache-2.0 AND CNRI-Python / MIT | |
| onnxruntime | **not installed** (optional GLiNER extra) | MIT | not needed for PyTorch CPU path |

## 3. Presidio baseline (W07; audit only, NOT installed in this work package)

| Package | Version seen | License | Notes |
|---|---|---|---|
| presidio-analyzer | 2.2.366 (py>=3.11,<3.15) | MIT | authoritative repo `https://github.com/data-privacy-stack/presidio` (plan §4) |
| spacy | 3.8.18 | MIT | required by Presidio; spaCy language models need their own per-model license check at W07 |
| phonenumbers / pydantic / regex / pyyaml / click | 9.0.43 / 2.14.3 / … | Apache-2.0 / MIT / Apache-2.0 AND CNRI-Python / MIT / BSD-3-Clause (classifier) | |

Verdict: **license-compatible**; install and spaCy model choice deferred to W07.

## 4. Post-install verification (actual `.venv`, 2026-11-09)

- Installed with `pip install --no-cache-dir --only-binary=:all: -r requirements-w04.txt` into the project `.venv` only; full resolved set in `requirements-w04.lock.txt` (39 packages incl. pip/setuptools).
- **Added during W04:** `protobuf==7.36.2` — **BSD-3-Clause** (PyPI); required by `transformers` to read the SentencePiece `spm.model`.
- License metadata (`importlib.metadata`: License-Expression, else classifiers) of every installed distribution: all report OSI licenses — Apache-2.0, MIT, BSD-2/3-Clause, ISC, PSF-2.0, MPL-2.0 (tqdm, with MIT), CNRI-Python (regex, with Apache-2.0), 0BSD/Zlib/CC0 (numpy components). **No UNKNOWN, proprietary or non-commercial package license.**
- Notable transitive packages: `hf-xet` 1.8.0 (Apache-2.0, Hub download backend), `httpx2`/`httpcore2` (BSD-3-Clause), `rich`/`typer` (MIT), `sympy`/`networkx`/`mpmath` (BSD).
- `torch` = `2.15.0+cpu`; `torch.cuda.is_available()` False; build flags `USE_CUDA=0`.
- **C1 confirmed:** `torch.__config__.show()` reports `BLAS_INFO=mkl, LAPACK_INFO=mkl, USE_MKL=ON`, and `torch/lib` contains `libiomp5md.dll` / `libiompstubs5md.dll` (Intel OpenMP). oneDNN ("MKL-DNN") itself is Apache-2.0.
- **C3 closed:** the project-local HF cache contains only `microsoft/mdeberta-v3-base` `config.json` at the pinned revision; no encoder weights and no `pytorch_model.bin` were downloaded.

## 4b. Presidio environment (W07, separate `.venv-presidio`, 2026-11-09)
- Installed `presidio-analyzer==2.2.366` + spaCy `en_core_web_sm` 3.8.0 (wheel from the official `explosion/spacy-models` GitHub release; model meta `license: MIT`, 12 MB, `spacy_version >=3.8.0,<3.9.0`). Lock: `requirements-presidio.lock.txt` (54 distributions, all report OSI licenses).
- Separate venv because Presidio pins `numpy<2.5.0` while the model env uses numpy 2.5.4.
- **C5 (note):** `en_core_web_sm` weights are MIT, but its model card lists OntoNotes 5 as a training source licensed commercially by Explosion. Used only as a research comparator, not in the app.

## 5. Concerns

| ID | Concern | Status / mitigation |
|---|---|---|
| C1 | The PyPI Windows `torch` wheel is built with Intel MKL (statically linked BLAS/LAPACK) and ships the Intel OpenMP runtime (`libiomp5md.dll`). These Intel components are free to use and redistribute but are **not OSI-licensed** (exact Intel license text not re-verified here). Torch's own PyPI expression lists only OSI licenses. | **OPEN — owner/advisor decision D21.** Not paid, not cloud, not telemetry. Options: (a) accept as part of the standard upstream PyTorch distribution and disclose; (b) fully-OSS build (e.g. an OpenBLAS-based PyTorch, after its own audit); (c) run inference via ONNX Runtime (MIT) if it meets latency. W04 measurements used option (a) for feasibility only. |
| C2 | `huggingface_hub` sends anonymous usage telemetry by default and may resolve the model online. | **MITIGATED** in W04 scripts: `HF_HUB_DISABLE_TELEMETRY=1`; after download, load from local snapshot with `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`. |
| C3 | GLiNER may fetch base-encoder (`microsoft/mdeberta-v3-base`) config/tokenizer files; it must not need the encoder's separate ~1 GB weights. | **CLOSED** (§4): only pinned `config.json`, `tokenizer_config.json`, `spm.model` fetched. Note: `GLiNER.from_pretrained(<hub id>)` would download the *whole* repo incl. pickle `pytorch_model.bin`; the W04 script avoids this by pre-downloading only allowed files. |
| C4 | Package versions above are very recent (released Oct–Nov 2026). | Pinned exactly in `requirements-w04.txt`; re-run audit on upgrade. |

## 6. Verdict
**W01 PASS (pre-install):** the approved checkpoint, its base encoder and all direct required packages carry OSI-approved licenses (Apache-2.0 / MIT / BSD family / MPL-2.0). No paid, gated or non-commercial component is required.

**Post-install (W04):** all 39 installed Python distributions report OSI licenses. **One open item:** C1 — Intel MKL/OpenMP runtimes bundled inside the Windows PyTorch wheel (free, non-OSI). Decision D21 pending; does not involve payment, cloud or telemetry.
