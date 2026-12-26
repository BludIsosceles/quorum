# Models built on another lab's model

**The rule.** A family is the lab that trained the model. A model built on another lab's model was trained by two, so it
belongs to both, whatever its name shows, and quorum refuses it on either side of a check. A name that shows both labs
(`deepseek-r1-distill-qwen-32b`) is refused as it stands. **This page is for the names that show only the lab that
published them.** They are listed in `ON_ANOTHERS_BASE` in `quorum.py`, and the refusal says which base it is.

**Where the line is.** Another lab's whole language model inside a model counts, whether the model was trained on from it or
has it for its encoder (MiniMax-H3, DeepSeek-OCR-2). An encoder of images alone (SigLIP, CLIP) does not, or nearly every
model that sees would be refused with every other. Makers of pictures and video by other labs that read their text with a
third lab's model were not looked for.

**What is not known stays refused.** Under one name, Nemotron, NVIDIA publishes models of its own and others built on
Qwen, Mistral or Gemma. So its entry is no longer "whatever begins with `nemotron-`" but the lines that its own cards say
it trained, and every other Nemotron is unknown. The other labs are still known by how a name begins (`kimi-`,
`deepseek-`): **a new model of theirs on another lab's base passes as their own until somebody adds it here.**

**One is counted with both labs instead, by a ruling of 23 December 2026:** SWE-2.1, which Cognition trained from Kimi K3.
It may check anything but its two labs' work. **Two are not settled:** SWE-1.7 and SWE-2, for which Cognition names Kimi
as well. quorum still takes them for Cognition's alone, so do not lean on a check between either of them and Kimi.

A program copied each line under "What it says" from the page beside it on 26 December 2026. A card can change, so the
link is to the commit that was read; Ollama's pages have none. The last two columns are what the earlier releases made of
the id. A lab's word there means that **the release took the model for that lab's own, and let it check the work of its
own base.** (v0.1 went by the label of a lane, whatever the model.)

## Refused, though the name shows one lab

| Model | What it says | Read at | v0.2.0 | v0.3.0 |
|---|---|---|---|---|
| `nvidia/Nemotron-Orchestrator-8B` | `base_model: - Qwen/Qwen3-8B` | [26df4b9](https://huggingface.co/nvidia/Nemotron-Orchestrator-8B/blob/26df4b9aad5abdc5b7871ee4c71063ce888feb26/README.md) | refused | nemotron |
| `nvidia/Nemotron-Terminal-8B` | `**Nemotron-Terminal** is a family of models specialized for autonomous terminal interaction, fine-tuned from the Qwen3 (8B, 14B, and 32B).` | [bb14135](https://huggingface.co/nvidia/Nemotron-Terminal-8B/blob/bb1413579351dfada0c203699ea32d2d08f0942c/README.md) | refused | nemotron |
| `nvidia/Nemotron-Terminal-14B` | `**Nemotron-Terminal** is a family of models specialized for autonomous terminal interaction, fine-tuned from the Qwen3 (8B, 14B, and 32B).` | [fa6f29a](https://huggingface.co/nvidia/Nemotron-Terminal-14B/blob/fa6f29a51305285c6a396049f5bb359ae505ef6c/README.md) | refused | nemotron |
| `nvidia/Nemotron-Terminal-32B` | `**Nemotron-Terminal** is a family of models specialized for autonomous terminal interaction, fine-tuned from the Qwen3 (8B, 14B, and 32B).` | [a6794af](https://huggingface.co/nvidia/Nemotron-Terminal-32B/blob/a6794afe7fcce15a44a02c0a8d54616f0bed81f1/README.md) | refused | nemotron |
| `nvidia/Nemotron-Cascade-8B` | `Nemotron-Cascade-8B is post-trained from the [Qwen3-8B-Base](https://huggingface.co/Qwen/Qwen3-8B-Base) model.` | [276a779](https://huggingface.co/nvidia/Nemotron-Cascade-8B/blob/276a779fe0c1fe2d63a68fd573fec7b4b0a1907e/README.md) | refused | nemotron |
| `nvidia/Nemotron-Cascade-8B-Thinking` | `Nemotron-Cascade-8B-Thinking is post-trained from the [Qwen3-8B-Base](https://huggingface.co/Qwen/Qwen3-8B-Base) model, and it achieves best-in-class performance across a wide range of benchmarks.` | [922c4fe](https://huggingface.co/nvidia/Nemotron-Cascade-8B-Thinking/blob/922c4fe0b33248fa02d2ed450046755f6442e638/README.md) | refused | nemotron |
| `nvidia/Nemotron-Cascade-14B-Thinking` | `Nemotron-Cascade-14B-Thinking is post-trained from the [Qwen3-14B Base](https://huggingface.co/Qwen/Qwen3-14B-Base) model, and it achieves best-in-class performance across a wide range of benchmarks.` | [8aa18a0](https://huggingface.co/nvidia/Nemotron-Cascade-14B-Thinking/blob/8aa18a07ea16c52261675f766ed2ea3ec80ea841/README.md) | refused | nemotron |
| `nvidia/Nemotron-Research-GooseReason-4B-Instruct` | `base_model: - Qwen/Qwen3-4B-Instruct-2507` | [8219793](https://huggingface.co/nvidia/Nemotron-Research-GooseReason-4B-Instruct/blob/82197937b873740604d04f3df7bab0decefe5ab5/README.md) | refused | nemotron |
| `nvidia/Nemotron-Labs-Agent-Context-Aware-Rerank-4B` | `base_model: - Qwen/Qwen3-Reranker-4B` | [53450dd](https://huggingface.co/nvidia/Nemotron-Labs-Agent-Context-Aware-Rerank-4B/blob/53450dd7659b9b14e55096816fe09b5f49539510/README.md) | refused | nemotron |
| `nvidia/nemotron-labs-audio-visual-flamingo-hf` | `- a Qwen2.5-7B-family decoder-only language backbone` | [891a0d3](https://huggingface.co/nvidia/nemotron-labs-audio-visual-flamingo-hf/blob/891a0d3076f59b4499b699edaee37576c2ddf634/README.md) | refused | nemotron |
| `nvidia/Nemotron-3-Embed-1B-BF16` | `base_model: - mistralai/Ministral-3-3B-Instruct-2512` | [0cdc5d1](https://huggingface.co/nvidia/Nemotron-3-Embed-1B-BF16/blob/0cdc5d16d358570653f9cbc2cff1f15cdf47cbdb/README.md) | refused | nemotron |
| `nvidia/Nemotron-3-Embed-8B-BF16` | `base_model: - mistralai/Ministral-3-8B-Instruct-2512` | [70cddd3](https://huggingface.co/nvidia/Nemotron-3-Embed-8B-BF16/blob/70cddd3786bb2d033367b1d67646ea9fdc2aa5b9/README.md) | refused | nemotron |
| `nvidia/Nemotron-3-Embed-1B-NVFP4` | `- **Network Architecture:** [Ministral-3-3B-Instruct-2512](https://huggingface.co/mistralai/Ministral-3-3B-Instruct-2512)-based pruned encoder` | [14da065](https://huggingface.co/nvidia/Nemotron-3-Embed-1B-NVFP4/blob/14da0654050f2f01f2b8f93ac580e3972cf9d83a/README.md) | refused | nemotron |
| `nvidia/Nemotron-3.5-Embed-1B-BF16` | `base_model: - mistralai/Ministral-3-3B-Instruct-2512-BF16` | [ab4d88a](https://huggingface.co/nvidia/Nemotron-3.5-Embed-1B-BF16/blob/ab4d88adee8bd90a9435da5cc3c44088d9e9faa1/README.md) | refused | nemotron |
| `nvidia/Nemotron-3.5-Embed-1B-NVFP4` | `**Additional Information:** The [Ministral-3-3B-Instruct-2512-BF16](https://huggingface.co/mistralai/Ministral-3-3B-Instruct-2512-BF16) and [Ministral-3-8B-Instruct-2512-BF16](https://huggingface.co/mistralai/Ministral-3-8B-Instruct-2512-BF16) base models are governed by the [Apache License, Version 2.0](https://www.apache.org/licenses/LICENSE-2.0.txt).` | [568022c](https://huggingface.co/nvidia/Nemotron-3.5-Embed-1B-NVFP4/blob/568022c49584f4b9b596f43070ec9b1f5e7480e5/README.md) | refused | nemotron |
| `nvidia/Nemotron-3.5-Embed-8B-BF16` | `base_model: - mistralai/Ministral-3-8B-Instruct-2512-BF16` | [a9e9f4e](https://huggingface.co/nvidia/Nemotron-3.5-Embed-8B-BF16/blob/a9e9f4e2bcfbebc07bfc37f415e90ec88e3ed894/README.md) | refused | nemotron |
| `nvidia/Nemotron-3.5-Embed-8B-NVFP4` | `base_model: - mistralai/Ministral-3-8B-Instruct-2512-BF16` | [4b87b45](https://huggingface.co/nvidia/Nemotron-3.5-Embed-8B-NVFP4/blob/4b87b4556ec5320fe8fec698c2f56c8dbd3c2040/README.md) | refused | nemotron |
| `nvidia/Nemotron-3.5-Rerank-1B-BF16` | `base_model: - mistralai/Ministral-3-3B-Instruct-2512-BF16` | [d92998e](https://huggingface.co/nvidia/Nemotron-3.5-Rerank-1B-BF16/blob/d92998e5f2759b9668c592dc1a7bd41fc8448ef6/README.md) | refused | nemotron |
| `nvidia/Nemotron-3.5-Rerank-1B-NVFP4` | `base_model: - mistralai/Ministral-3-3B-Instruct-2512-BF16` | [0f4b9b9](https://huggingface.co/nvidia/Nemotron-3.5-Rerank-1B-NVFP4/blob/0f4b9b908e6ea0ae6669e9158672f899ef9fb307/README.md) | refused | nemotron |
| `nvidia/Nemotron-3.5-Rerank-8B-BF16` | `base_model: - mistralai/Ministral-3-8B-Instruct-2512-BF16` | [a83e1ff](https://huggingface.co/nvidia/Nemotron-3.5-Rerank-8B-BF16/blob/a83e1ff1cc02745110586d723807b0ee0e09c422/README.md) | refused | nemotron |
| `nvidia/Nemotron-3.5-Rerank-8B-NVFP4` | `**Additional Information:** The [Ministral-3-8B-Instruct-2512-BF16](https://huggingface.co/mistralai/Ministral-3-8B-Instruct-2512-BF16) base model is governed by the [Apache License, Version 2.0](https://www.apache.org/licenses/LICENSE-2.0.txt).` | [b96668b](https://huggingface.co/nvidia/Nemotron-3.5-Rerank-8B-NVFP4/blob/b96668bf1022b52a9ea357ea118104c6327bb72d/README.md) | refused | nemotron |
| `nvidia/Nemotron-3-Content-Safety` | `base_model: - google/gemma-3-4b-it` | [b47f6f6](https://huggingface.co/nvidia/Nemotron-3-Content-Safety/blob/b47f6f6c18dc7d11a786abbbca2510cba58ede20/README.md) | refused | nemotron |
| `nvidia/Nemotron-3.5-Content-Safety` | `The Nemotron 3.5 Content Safety model is a small language model (SLM) that uses Google's Gemma-3-4B-it as the base and is fine-tuned by NVIDIA on multimodal, multilingual, and reasoning-oriented content-safety datasets.` | [35645ed](https://huggingface.co/nvidia/Nemotron-3.5-Content-Safety/blob/35645ed3543b7e7ffaed2e788699e57a5051497c/README.md) | refused | nemotron |
| `nvidia/Nemotron-Content-Safety-Reasoning-4B` | `base_model: - google/gemma-3-4b-it` | [29da6ec](https://huggingface.co/nvidia/Nemotron-Content-Safety-Reasoning-4B/blob/29da6ec41d9c710d937afcd41f65e241ab822792/README.md) | refused | nemotron |
| `moonshotai/Kimi-Dev-72B` | `base_model: - Qwen/Qwen2.5-72B` | [8791d79](https://huggingface.co/moonshotai/Kimi-Dev-72B/blob/8791d7981945752a51f692d66f2bbfb3573c9722/README.md) | k3 | k3 |
| `moonshotai/Kimi-Audio-7B` | `The model is based and modified from [Qwen 2.5-7B](https://github.com/QwenLM/Qwen2.5).` | [d90be71](https://huggingface.co/moonshotai/Kimi-Audio-7B/blob/d90be7113cd5be6bcf54fae2aabcad060a23f6cf/README.md) | k3 | k3 |
| `moonshotai/Kimi-Audio-7B-Instruct` | `The model is based and modified from [Qwen 2.5-7B](https://github.com/QwenLM/Qwen2.5).` | [9a82a84](https://huggingface.co/moonshotai/Kimi-Audio-7B-Instruct/blob/9a82a84c37ad9eb1307fb6ed8d7b397862ef9e6b/README.md) | k3 | k3 |
| `MiniMaxAI/MiniMax-H3` | `- The H3\-Encoder uses the full pretrained weights of Qwen3\-VL\-32B and provides the hidden states from its 50th layer to the H3\-Omni\-Transformer\.` | [1225329](https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/12253298adb81e36757eabebb81d2ba1c0cc70cc/README.md) | minimax | minimax |
| `MiniMaxAI/MiniMax-H3-Image` | `- **Text encoder**: the full Qwen3-VL text encoder of MiniMax-H3, unchanged.` | [8ced600](https://huggingface.co/MiniMaxAI/MiniMax-H3-Image/blob/8ced60068623def5b74b4d10558117cb61d6482d/README.md) | minimax | minimax |
| `MiniMaxAI/MiniMax-H3-Image-PE` | `base_model: - Qwen/Qwen3.8-27B` | [35603d4](https://huggingface.co/MiniMaxAI/MiniMax-H3-Image-PE/blob/35603d4b63949afa12cb098227fffefedf081afa/README.md) | minimax | minimax |
| `MiniMaxAI/MiniMax-Music3` | `The Global LLM is initialized from Qwen3-8B.` | [1b525cc](https://huggingface.co/MiniMaxAI/MiniMax-Music3/blob/1b525ccb685ae809f33027c51c351eeb5833cf72/README.md) | minimax | minimax |
| `deepseek-ai/DeepSeek-OCR-2` | `The vision tokenizer is initialized from DeepEncoder, and the LLM-like encoder from Qwen2-0.5B-base.` | [arXiv 2601.20552v1](https://arxiv.org/html/2601.20552v1), 26 December 2026 | deepseek | deepseek |

## The same under Ollama's short names

| Name | What the page says | Read at | v0.2.0 | v0.3.0 |
|---|---|---|---|---|
| `deepseek-r1`, `deepseek-r1:latest`, `deepseek-r1:8b` | `DeepSeek-R1-0528-Qwen3-8B` | [ollama.com/library/deepseek-r1](https://ollama.com/library/deepseek-r1), 26 December 2026 | deepseek | deepseek |
| `deepseek-r1:1.5b` | `DeepSeek-R1-Distill-Qwen-1.5B` | [ollama.com/library/deepseek-r1](https://ollama.com/library/deepseek-r1), 26 December 2026 | deepseek | deepseek |
| `deepseek-r1:7b` | `DeepSeek-R1-Distill-Qwen-7B` | [ollama.com/library/deepseek-r1](https://ollama.com/library/deepseek-r1), 26 December 2026 | deepseek | deepseek |
| `deepseek-r1:14b` | `DeepSeek-R1-Distill-Qwen-14B` | [ollama.com/library/deepseek-r1](https://ollama.com/library/deepseek-r1), 26 December 2026 | deepseek | deepseek |
| `deepseek-r1:32b` | `DeepSeek-R1-Distill-Qwen-32B` | [ollama.com/library/deepseek-r1](https://ollama.com/library/deepseek-r1), 26 December 2026 | deepseek | deepseek |
| `deepseek-r1:70b` | `DeepSeek-R1-Distill-Llama-70B` | [ollama.com/library/deepseek-r1](https://ollama.com/library/deepseek-r1), 26 December 2026 | deepseek | deepseek |
| `mimo-v2.6`, `mimo-v2.6:latest`, `mimo-v2.6:9b` | `Fine-tuned from Qwen3.5-9B on MiMo-generated data, it works with text and images and supports thinking and tool use.` | [ollama.com/library/mimo-v2.6](https://ollama.com/library/mimo-v2.6), 26 December 2026 | refused | mimo |
| `nemotron-3.5-bolt:e2b`, `nemotron-3.5-bolt:e4b` | `Bolt E2B and E4B are small models post-trained by NVIDIA from Gemma 4 E2B and E4B.` | [ollama.com/library/nemotron-3.5-bolt](https://ollama.com/library/nemotron-3.5-bolt), 26 December 2026 | refused | nemotron |

`deepseek-r1` with DeepSeek's name in the path (`deepseek/deepseek-r1`) is its own large model and keeps its family, and so
does `deepseek-r1:671b`. Of Xiaomi's own there is none called plain MiMo-V2.6: they are `mimo-v2.6-pro` and `mimo-v2.6-flash`.

Uploads shorten them too, and are refused the same way: `MiniMax-Music-3`, `MiMo-V2.6-9B`, `deepseek-r1-distill-8b`,
`DeepSeek-1.5B`. Xiaomi has no other 9B, and DeepSeek has nothing of 1.5, 8, 14, 32 or 70B but its distills.

## NVIDIA's own lines

| Known here as | What it says | Read at |
|---|---|---|
| `nemotron-3-nano` | `Nemotron-3-Nano-30B-A3B-BF16 is a large language model (LLM) trained from scratch by NVIDIA, and designed as a unified model for both reasoning and non-reasoning tasks.` | [bf77c31](https://huggingface.co/nvidia/NVIDIA-Nemotron-3-Nano-30B-A3B-BF16/blob/bf77c3174f68ad409e1c2aa60daeb46e32d1c606/README.md) |
| `nemotron-3-nano-omni-30b-a3b-reasoning` | `- [Nemotron 3 Nano LLM (30B A3B)](https://huggingface.co/nvidia/NVIDIA-Nemotron-3-Nano-30B-A3B-BF16) — 31B-parameter Mamba2-Transformer hybrid MoE backbone with ~3B active parameters per token.` | [e5e9932](https://huggingface.co/nvidia/Nemotron-3-Nano-Omni-30B-A3B-Reasoning-BF16/blob/e5e9932441de940c9a62185c870ea5bcd4cd24e2/README.md) |
| `nemotron-3-nano-4b` | `NVIDIA-Nemotron-3-Nano-4B-BF16 is a small language model (SLM) trained from scratch by NVIDIA, and designed as a unified model for both reasoning and non-reasoning tasks.` | [dfaf35d](https://huggingface.co/nvidia/NVIDIA-Nemotron-3-Nano-4B-BF16/blob/dfaf35de3e30f1867dd8dbc38a7fc9fb52d3914f/README.md) |
| `nemotron-3-super` | `**Nemotron-3-Super-120B-A12B-BF16** is a large language model (LLM) trained by NVIDIA, designed to deliver strong agentic, reasoning, and conversational capabilities.` | [2dc98e2](https://huggingface.co/nvidia/NVIDIA-Nemotron-3-Super-120B-A12B-BF16/blob/2dc98e2afe4face0e4ce40972a915c45368bd34a/README.md) |
| `nemotron-3-ultra` | `**Nemotron-3-Ultra-550B-A55B-BF16** is a frontier-scale large language model (LLM) trained by NVIDIA, designed to deliver strong agentic, reasoning, and conversational capabilities.` | [77df655](https://huggingface.co/nvidia/NVIDIA-Nemotron-3-Ultra-550B-A55B-BF16/blob/77df655d5e9f8362164ed14dd8b48f8bce657498/README.md) |
| `nemotron-3.5-super-vl` | `The language backbone is initialized from Nemotron 3 Super Base.` | [fb0ee0b](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Super-VL-120B-A12B-BF16/blob/fb0ee0bc6b3f70342afd8d84cb80dbadbaa8a1fe/README.md) |
| `nemotron-3.5-lightning` | `**NVIDIA-Nemotron-3.5-Lightning-30B-A3B-BF16** is a large language model (LLM) trained by NVIDIA.` | [a9904d2](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-BF16/blob/a9904d24bcc1d289a1950fa9d2b978c47cf903b9/README.md) |
| `nemotron-3.5-bolt` | `base_model: nvidia/NVIDIA-Nemotron-3.5-Super-VL-120B-A12B-BF16` | [e09a4ce](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Bolt-74B-A9B-BF16/blob/e09a4cedb1787db1760375ee5539f222cae0c672/README.md) |
| `nemotron-nano-9b-v2` | `NVIDIA-Nemotron-Nano-9B-v2 is a large language model (LLM) trained from scratch by NVIDIA, and designed as a unified model for both reasoning and non-reasoning tasks.` | [6533e8d](https://huggingface.co/nvidia/NVIDIA-Nemotron-Nano-9B-v2/blob/6533e8de2c68e4536bf7c411d7a3ce5734111476/README.md) |
| `nemotron-nano-12b-v2` | `NVIDIA-Nemotron-Nano-12B-v2 is a large language model (LLM) trained from scratch by NVIDIA, and designed as a unified model for both reasoning and non-reasoning tasks.` | [f428df0](https://huggingface.co/nvidia/NVIDIA-Nemotron-Nano-12B-v2/blob/f428df0ec725fed457b89cfca54dc26500fb88c1/README.md) |
| `nemotron-nano-12b-v2-vl` | `Language Encoder: NVIDIA-Nemotron-Nano-12B-v2` | [ca9543b](https://huggingface.co/nvidia/NVIDIA-Nemotron-Nano-12B-v2-VL-BF16/blob/ca9543b126e8bf3176916d3d305ccc415f89fd4d/README.md) |
| `nemotron-cascade-2` | `It is post-trained from the [Nemotron-3-Nano-30B-A3B-Base](https://huggingface.co/nvidia/NVIDIA-Nemotron-3-Nano-30B-A3B-Base-BF16).` | [6327cdb](https://huggingface.co/nvidia/Nemotron-Cascade-2-30B-A3B/blob/6327cdbcf907e1c7cec9cb29fb6e6cebdf8feaf7/README.md) |
| `nemotron-mini-4b` | `It is a fine-tuned version of [nvidia/Minitron-4B-Base](https://huggingface.co/nvidia/Minitron-4B-Base), which was pruned and distilled from [Nemotron-4 15B](https://arxiv.org/abs/2402.16819) using [our LLM compression technique](https://arxiv.org/abs/2407.14679).` | [791833e](https://huggingface.co/nvidia/Nemotron-Mini-4B-Instruct/blob/791833e92ebddb0bc2c1007f6d2b6764f886a2ae/README.md) |

## How they were found

On 26 December 2026 the public list of Hugging Face was asked for every model of the 25 accounts under which the labs of
`MODEL_FAMILIES` may publish there, and for the 4,000 most used of anybody's under each of 24 names of that table: 70,593
ids. For each that quorum gave to one lab, the bases that the cards' metadata name were followed to the end. Where a
lab's own model names none there, its card was searched for a sentence that does: 561 cards, of which 73 could not be
read, nearly all because they ask for an account. Ollama's library was read for the names of these labs.

NVIDIA has 98 models there whose id begins with `nemotron-`, and v0.3 took 97 of them for its own. 25 are built on
another lab's (the 24 above, and the checkpoints of one of them), 7 are of the lines in the last table, and 66 are
unknown here until somebody vouches for them.

DeepSeek-OCR-2's card says nothing of a base, and its paper does. The papers of the others were not searched.

**What this cannot see:** a card that says nothing of a base; a model that is no public file; another host's short names;
and a stranger's upload under a lab's name, which is taken at its word (`somebody/claude-opus-…`, on a Qwen). Of the
21,203 public ids above that quorum still gives to one lab, 347 have a base of another lab's by their own cards.
