I'll help you find relevant work on LLMs as paper reviewers and AI-powered scientific research assistants. Let me search across multiple angles to capture this emerging

<alphaxiv-thinking-title title="Analyzing search results" />

Based on my search, I've identified a rich and rapidly growing body of research on using LLMs for automated paper review and AI-powered scientific research assistance. Here is a structured overview of the key research directions and representative papers:

---

## 1. Automated Paper Review Systems

This is one of the most active areas, driven by the "peer review crisis"—growing submission volumes overwhelming reviewer capacity. Key contributions include:

### Foundational and Early Work

**ReviewerGPT? An Exploratory Study on Using Large Language Models for Paper Reviewing** ([arxiv.org/abs/2306.00622](https://arxiv.org/abs/2306.00622)) by Carnegie Mellon University (2023) was among the first systematic explorations of whether LLMs could assist in scientific paper reviewing. The authors conducted pilot studies examining LLM capabilities for generating review comments.

### Recent Advances in Review Generation

**DeepReview: Improving LLM-based Paper Review with Human-like Deep Thinking Process** ([arxiv.org/abs/2503.08569](https://arxiv.org/abs/2503.08569)) introduces methods to enhance review quality by mimicking human deep thinking processes. The work addresses key challenges in existing LLM-based review systems including superficial analysis and lack of critical depth.

**OpenReviewer: A Specialized Large Language Model for Generating Critical Scientific Paper Reviews** ([arxiv.org/abs/2412.11948](https://arxiv.org/abs/2412.11948)) presents Llama-OpenReviewer-8B, an open-source system specifically fine-tuned for generating peer reviews of ML/AI conference papers, focusing on critical evaluation capabilities.

**Reviewing Scientific Papers for Critical Problems With Reasoning LLMs: Baseline Approaches and Automatic Evaluation** ([arxiv.org/abs/2505.23824](https://arxiv.org/abs/2505.23824)) from University of Washington examines using reasoning-capable LLMs to identify critical problems in papers, proposing baseline approaches and automatic evaluation frameworks.

---

## 2. Evaluation and Limitations of LLM Reviewers

Understanding when and why LLM-based reviews succeed or fail is crucial:

**Mind the Blind Spots: A Focus-Level Evaluation Framework for LLM Reviews** ([arxiv.org/abs/2502.17086](https://arxiv.org/abs/2502.17086)) presents a framework for evaluating whether LLM reviews capture all important aspects of papers. The authors identify critical blind spots where LLMs systematically miss key issues.

**Automatic Reviewers Fail to Detect Faulty Reasoning in Research Papers: A New Counterfactual Evaluation Framework** ([arxiv.org/abs/2508.21422](https://arxiv.org/abs/2508.21422)) reveals significant limitations—LLMs can miss faulty reasoning and may perpetuate biases. The authors propose counterfactual evaluation methods to assess robustness.

**Can LLMs Identify Critical Limitations within Scientific Research? A Systematic Evaluation on AI Research Papers** ([arxiv.org/abs/2507.02694](https://arxiv.org/abs/2507.02694)) from Yale systematically evaluates LLM capabilities for identifying critical paper limitations, finding significant gaps compared to human reviewers.

**When Reject Turns into Accept: Quantifying the Vulnerability of LLM-Based Scientific Reviewers to Indirect Prompt Injection** ([arxiv.org/abs/2512.10449](https://arxiv.org/abs/2512.10449)) explores security vulnerabilities—how adversarial inputs can manipulate LLM review outputs, raising concerns about deployment safety.

---

## 3. AI Scientist Systems: Autonomous Research

Beyond review assistance, more ambitious systems aim to automate the entire research pipeline:

**The AI Scientist: Towards Fully Automated Open-Ended Scientific Discovery** ([arxiv.org/abs/2408.06292](https://arxiv.org/abs/2408.06292)) from Oxford, UBC, Vector Institute, and Sakana AI is a foundational work proposing an end-to-end system for autonomous research. The paper articulates this as "one of the grand challenges of artificial general intelligence."

**The AI Scientist-v2: Workshop-Level Automated Scientific Discovery via Agentic Tree Search** ([arxiv.org/abs/2504.08066](https://arxiv.org/abs/2504.08066)) extends this with agentic tree search capabilities, aiming for "workshop-level" discovery quality.

**AI-Researcher: Autonomous Scientific Innovation** ([arxiv.org/abs/2505.18705](https://arxiv.org/abs/2505.18705)) from HKU leverages LLM reasoning and coding capabilities combined with agentic frameworks for scientific innovation.

**CycleResearcher: Improving Automated Research via Automated Review** ([arxiv.org/abs/2411.00816](https://arxiv.org/abs/2411.00816)) introduces a feedback loop where automated review improves automated research generation—connecting the two themes of this research area.

---

## 4. Multi-Agent and Collaborative Research Systems

**AgentRxiv: Towards Collaborative Autonomous Research** ([arxiv.org/abs/2503.18102](https://arxiv.org/abs/2503.18102)) from ETH Zurich proposes systems where multiple AI agents collaborate on research, mimicking how scientific progress actually occurs through incremental contributions from many researchers.

**OmniScientist: Toward a Co-evolving Ecosystem of Human and AI Scientists** ([arxiv.org/abs/2511.16931](https://arxiv.org/abs/2511.16931)) envisions a future ecosystem where human and AI scientists co-evolve, covering hypothesis generation through manuscript preparation.

---

## 5. Survey Papers and Comprehensive Overviews

For anyone entering this field, these survey papers provide essential background:

**Large language models for automated scholarly paper review: A survey** ([arxiv.org/abs/2501.10326](https://arxiv.org/abs/2501.10326)) provides a comprehensive survey specifically focused on LLM-based paper review systems.

**LLM4SR: A Survey on Large Language Models for Scientific Research** ([arxiv.org/abs/2501.04306](https://arxiv.org/abs/2501.04306)) covers LLM applications across the entire research lifecycle—not just review, but hypothesis generation, experimentation, and writing.

**Transforming Science with Large Language Models: A Survey on AI-assisted Scientific Discovery, Experimentation, Content Generation, and Evaluation** ([arxiv.org/abs/2502.05151](https://arxiv.org/abs/2502.05151)) is a multi-institution survey covering diverse applications including research assistance.

**Towards Scientific Intelligence: A Survey of LLM-based Scientific Agents** ([arxiv.org/abs/2503.24047](https://arxiv.org/abs/2503.24047)) focuses specifically on agent-based systems for scientific tasks.

---

## 6. Security, Bias, and Ethics

**Justice in Judgment: Unveiling (Hidden) Bias in LLM-assisted Peer Reviews** ([arxiv.org/abs/2509.13400](https://arxiv.org/abs/2509.13400)) examines bias issues in LLM-generated reviews.

**When Your Reviewer is an LLM: Biases, Divergence, and Prompt Injection Risks in Peer Review** ([arxiv.org/abs/2509.09912](https://arxiv.org/abs/2509.09912)) provides a multi-dimensional analysis of risks including bias divergence across models and prompt injection vulnerabilities.

**Do LLMs Favor LLMs? Quantifying Interaction Effects in Peer Review** ([arxiv.org/abs/2601.20920](https://arxiv.org/abs/2601.20920)) explores whether LLMs exhibit bias toward AI-generated content—a critical question as both paper writing and reviewing become AI-assisted.

---

## Key Themes and Open Challenges

| Challenge | Representative Work |
|-----------|-------------------|
| **Review Quality** | DeepReview, OpenReviewer |
| **Evaluation Frameworks** | Mind the Blind Spots, ReviewEval |
| **Safety/Security** | Prompt injection studies |
| **Bias & Fairness** | Justice in Judgment |
| **Autonomous Research** | The AI Scientist, AI-Researcher |
| **Multi-Agent Systems** | AgentRxiv, OmniScientist |

The field is evolving rapidly, with a noticeable shift from simple "LLM-as-reviewer" approaches toward sophisticated multi-agent systems that combine review, research generation, and human-AI collaboration. Key unresolved questions include how to ensure LLM reviewers detect subtle errors, resist adversarial manipulation, and appropriately calibrate confidence in their assessments.