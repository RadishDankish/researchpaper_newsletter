# Complete Research-Domain Master List

## A practical map of publishable applied ML, AI, and scientific research areas

**Purpose.** This document is a broad but curated map of research areas
to monitor when searching for undergraduate-feasible research questions.
It emphasizes experimental, evaluation, robustness, data-centric, and
application-driven contributions rather than assuming that every project
must introduce a fundamentally new model architecture.

**Important distinction.** A domain is not itself a publishable idea. A
credible project still needs a precise research question, a defensible
novelty check, appropriate baselines, sound evaluation, and reproducible
evidence. Conference names below are discovery targets, not guarantees
of acceptance or rankings of equal prestige. Some venues are
conferences, some are symposia or meetings, and some are specialist
workshops.

------------------------------------------------------------------------

# Part I --- Research-domain taxonomy

## 1. LLM evaluation, reliability, and generalisation

**Scope** - Reasoning evaluation: mathematical, logical, compositional,
multi-step, and programmatic reasoning. - Generalisation to unseen
tasks, domains, formats, and distributions. - Contamination-resistant
evaluation and benchmark leakage. - Prompt and input robustness;
paraphrase, ordering, formatting, and representation sensitivity. -
Hallucination, factuality, faithfulness, and evidence attribution. -
Calibration, uncertainty estimation, selective prediction, and
abstention. - Long-context retrieval, reasoning, and position
sensitivity. - Multilingual and low-resource evaluation. - Dynamic,
adaptive, and continuously changing benchmarks. - Out-of-distribution
(OOD) evaluation and compositional generalisation. - Consistency,
reproducibility, and variance across runs. - LLM-as-a-judge reliability,
evaluator bias, and agreement with humans. - Scientific, mathematical,
and multimodal reasoning evaluation.

**Potential undergraduate-scale angles** - Test whether performance
survives structurally held-out task families rather than only new
examples. - Compare models on equivalent problems expressed through
different coordinate systems, notations, or surface forms. - Measure
whether benchmark scores are inflated by near-duplicate examples or
public training data. - Test whether reasoning traces predict
correctness or merely make incorrect answers more persuasive. - Evaluate
judge-model agreement across domains, difficulty levels, and answer
styles. - Build a dynamic benchmark where task rules or goals change
during an interaction.

**Relevant venues** - General ML/AI: NeurIPS, ICML, ICLR, AAAI, IJCAI,
AISTATS, UAI. - NLP: ACL, EMNLP, NAACL, EACL, COLING, COLM, CoNLL. -
Specialist/discovery: TMLR, EACL/ACL/NeurIPS/ICLR workshops,
evaluation-focused workshops.

## 2. RAG, information retrieval, and knowledge-grounded systems

**Scope** - Sparse, dense, and hybrid retrieval. - Embedding models,
indexing, reranking, and query expansion. - Query decomposition,
iterative retrieval, and adaptive retrieval. - Multi-hop retrieval and
graph-based RAG. - Long-document and multi-document question
answering. - Temporal retrieval and handling frequently updated
knowledge. - Multimodal and scientific RAG. - Citation faithfulness,
evidence attribution, and claim verification. - Retrieval evaluation,
answer quality, and end-to-end metrics. - Noisy, duplicated,
contradictory, incomplete, and poorly structured documents. - Retrieval
security, prompt injection, and poisoned knowledge sources.

**Potential angles** - Separate retrieval failure from generation
failure and quantify their contributions. - Test whether better
retrieval metrics reliably predict better answer quality. - Evaluate
retrieval under document updates, conflicting sources, or temporal
changes. - Compare graph retrieval with conventional chunk-based
retrieval on genuinely multi-hop tasks. - Measure error propagation from
OCR/layout extraction into downstream answers. - Build
evidence-sufficiency and citation-verification evaluations for
scientific papers.

**Relevant venues** - IR/data: SIGIR, WSDM, CIKM, KDD, The Web
Conference (WWW), ECIR, ICTIR. - NLP/ML: ACL, EMNLP, NAACL, NeurIPS,
ICLR, AAAI, IJCAI. - Specialist: TREC tracks, CLEF, SIGIR/ACL/NeurIPS
workshops.

## 3. Agents, tool use, and autonomous systems

**Scope** - Tool selection, function calling, and API interaction. -
Planning, task decomposition, and long-horizon execution. - Dynamic
environments and changing task requirements. - Error detection,
recovery, retries, and self-correction. - Agent memory, state
management, and context compression. - Multi-agent collaboration,
coordination, and communication. - Browser, web, and computer-use
agents. - Coding agents and repository-level tasks. - Agent evaluation,
benchmarks, and reproducibility. - Self-verification and
confidence-aware action selection. - Human-agent collaboration and
escalation. - Cost, latency, token use, and resource allocation. -
Prompt injection, tool security, and permission boundaries.

**Potential angles** - Evaluate recovery when tool schemas or task
requirements change mid-run. - Compare planning strategies under
identical tool budgets and environments. - Measure whether agent memory
improves long-horizon performance or preserves errors. - Test failure
detection and safe escalation when tools return malformed or
contradictory outputs. - Build evaluations that distinguish successful
completion from plausible-looking but incorrect action traces.

**Relevant venues** - General AI: NeurIPS, ICML, ICLR, AAAI, IJCAI,
AAMAS. - NLP: ACL, EMNLP, COLM. - Planning/robotics: ICAPS, CoRL, RSS,
ICRA, IROS. - Specialist: agent and tool-use workshops at major AI/NLP
venues.

## 4. Data-centric AI and learning with imperfect data

**Scope** - Label noise, weak labels, and annotation disagreement. -
Label-efficient learning, active learning, and human-in-the-loop
annotation. - Data selection, pruning, subset construction, and
curriculum design. - Deduplication and near-duplicate detection. -
Synthetic data generation and quality assessment. - Data quality,
provenance, and dataset documentation. - Data attribution and influence
estimation. - Distribution shift, imbalance, and long-tail learning. -
Missing data and incomplete observations. - Dataset bias, shortcut
learning, and spurious correlations. - Training-data contamination and
benchmark leakage. - Weakly supervised, semi-supervised, and
self-supervised learning. - Foundation-model data curation.

**Potential angles** - Quantify how duplicate samples affect benchmark
scores or model comparisons. - Compare data-selection methods when test
data come from a shifted distribution. - Test whether synthetic data
help rare classes without degrading calibration. - Study how label
disagreement affects model ranking and reported uncertainty. - Develop
practical data-quality checks for small scientific datasets.

**Relevant venues** - NeurIPS, ICML, ICLR, KDD, AAAI, IJCAI, ECML PKDD,
ICDM, AISTATS, SDM. - Specialist: TMLR and data-centric AI workshops.

## 5. Efficient inference, training, and ML systems

**Scope** - Quantisation, pruning, sparsity, and compression. -
Knowledge distillation and small language models. - Speculative decoding
and decoding acceleration. - KV-cache management and efficient
attention. - Mixture-of-experts and conditional computation. - Model
routing, cascades, and adaptive compute. - Inference scheduling,
batching, and serving. - Edge and on-device inference. -
Memory-efficient and distributed training. - Test-time compute and
inference-time scaling. - Latency, throughput, cost, and energy
efficiency. - GPU and accelerator optimisation.

**Potential angles** - Compare quality-cost trade-offs across realistic
workloads, not only isolated tokens/second. - Test quantisation
robustness on long-context, multilingual, or tool-use tasks. - Evaluate
adaptive model routing under latency and budget constraints. - Measure
whether smaller models can replace larger models in specific agent
sub-tasks. - Study how inference optimisations affect reliability, not
just average accuracy.

**Relevant venues** - MLSys, NeurIPS, ICML, ICLR. - Systems: OSDI, SOSP,
EuroSys, USENIX ATC, ASPLOS, ISCA, MICRO, HPCA, SC. - Specialist:
EuroMLSys and ML systems workshops.

## 6. Multimodal AI and document intelligence

**Scope** - Vision-language models and image-text understanding. -
Document understanding, OCR, layout analysis, and document question
answering. - Table, chart, diagram, and scientific-figure reasoning. -
Visual question answering and image-text retrieval. - Video
understanding and temporal grounding. - Audio-language models and
speech-text-vision systems. - Multimodal RAG and evidence grounding. -
Spatial and visual reasoning. - Cross-modal alignment and representation
learning. - Multimodal hallucination and modality consistency. -
Missing-modality and corruption robustness. - Image/video generation
evaluation.

**Potential angles** - Trace how OCR errors propagate into document QA
and RAG. - Compare layout-aware retrieval with text-only retrieval on
complex PDFs. - Test whether visual evidence actually supports generated
claims. - Evaluate consistency when the same information is presented as
text, a table, and a chart. - Build robust evaluations for scientific
papers, forms, or technical documents.

**Relevant venues** - CV: CVPR, ICCV, ECCV, WACV, BMVC, ACCV. - NLP/ML:
ACL, EMNLP, NeurIPS, ICLR, COLM. - Multimedia: ACM Multimedia, ICME,
ICIP. - Document specialists: ICDAR, DAS, DocEng. - Audio-related
multimodal work: Interspeech, ICASSP.

## 7. Medical AI and healthcare ML

**Scope** - Medical image classification, segmentation, detection, and
reconstruction. - Ophthalmology and retinal imaging. - Radiology,
pathology, and histopathology. - Brain imaging, EEG, ECG, and
physiological signals. - Clinical NLP and electronic health records. -
Diagnosis, prognosis, survival analysis, and risk prediction. -
Uncertainty, calibration, and selective prediction. - Cross-hospital,
cross-device, and cross-population adaptation. - Federated learning and
privacy-aware healthcare ML. - Medical foundation models and clinical
decision support.

**Potential angles** - Patient-level rather than image-level
generalisation. - Cross-device or cross-hospital robustness. -
Uncertainty under distribution shift and clinically meaningful
abstention. - Low-label adaptation and annotation efficiency. -
Reproducibility and leakage checks in medical imaging benchmarks.

**Relevant venues** - MICCAI, MIDL, ML4H, CHIL, ISBI, IEEE BHI, IEEE
EMBC. - Clinical informatics: AMIA, MedInfo. - Imaging: SPIE Medical
Imaging. - Relevant ML/AI workshops at NeurIPS, ICML, ICLR, AAAI.

## 8. Bioinformatics and computational biology

**Scope** - Genomics, DNA/RNA modelling, and variant-effect
prediction. - Genome annotation and regulatory genomics. -
Transcriptomics and single-cell RNA sequencing. - Spatial
transcriptomics and cell-type annotation. - Gene expression and gene
regulatory networks. - Epigenomics and chromatin accessibility. -
Protein sequence, structure, and function prediction. - Protein-protein
interactions and biological networks. - Proteomics, metabolomics, and
microbiome analysis. - Multi-omics integration. - Biological foundation
models and sequence models.

**Potential angles** - Test generalisation to unseen protein families or
sequence clusters. - Identify sequence-similarity leakage in biological
benchmarks. - Compare cross-dataset transfer and batch-correction
methods. - Study rare-cell detection and uncertainty in single-cell
data. - Evaluate whether pretrained biological representations
outperform simpler baselines under strict splits.

**Relevant venues** - ISMB, RECOMB, ECCB, PSB, BIBM, ACM-BCB, APBC, GIW,
ISBRA. - Workshops: MLCB, HiCOMB, NetBio.

## 9. Drug discovery and molecular ML

**Scope** - Molecular representations, fingerprints, and graph neural
networks. - Molecular property prediction. - Drug-target and drug-drug
interaction prediction. - Drug repurposing and virtual screening. -
Docking, binding affinity, and protein-ligand modelling. - ADMET and
toxicity prediction. - Molecular generation and lead optimisation. -
Reaction prediction and retrosynthesis. - Chemical language models and
molecular foundation models. - Materials property prediction and active
learning.

**Potential angles** - Scaffold-split versus random-split evaluation. -
Uncertainty on unseen chemical scaffolds. - Leakage and analogue bias in
molecular benchmarks. - Classical fingerprints versus GNNs under
realistic generalisation tests. - Class imbalance and calibration in
toxicity prediction.

**Relevant venues** - ISMB, RECOMB, PSB, BIBM, ACM-BCB. -
Chemistry/materials venues and AI-for-science workshops at NeurIPS,
ICML, and ICLR. - Relevant journals include JCIM and npj Computational
Materials.

## 10. Neuroscience and neural data modelling

**Scope** - Neural encoding and decoding. - Spike-train and
neural-response prediction. - Neural population activity and latent
dynamics. - Brain-computer interfaces. - EEG, MEG, and fMRI analysis. -
Connectomics and neural circuit modelling. - Sensory processing and
computational neuroscience. - Cognitive modelling and neural signal
processing. - Spiking neural networks and neuromorphic learning.

**Potential angles** - Generalisation across stimuli, subjects,
sessions, or recording devices. - Temporal context and latent-state
modelling. - Compare neural prediction models with interpretable or
classical baselines. - Evaluate uncertainty and robustness to stimulus
perturbations. - Study whether learned representations capture
biologically meaningful structure.

**Relevant venues** - COSYNE, CCN, CNS, Bernstein Conference, Society
for Neuroscience (SfN). - ML venues: NeurIPS, ICML, ICLR. -
Medical/neural imaging overlap: MICCAI, ISBI.

## 11. Scientific ML and dynamical systems

**Scope** - Dynamical systems, nonlinear dynamics, and chaos. - System
identification and state-space modelling. - ODE/PDE learning and
differential-equation discovery. - Physics-informed neural networks
(PINNs). - Neural operators and surrogate modelling. - Inverse problems
and parameter estimation. - Reduced-order models and scientific
emulators. - Data assimilation and numerical ML. - Uncertainty
quantification. - Computational fluid dynamics and physical
simulation. - Conservation laws, symmetries, and physical consistency. -
Scientific foundation models.

**Potential angles** - Generalisation across initial conditions,
parameters, and resolutions. - Physical consistency and conservation-law
violations. - Numerical stability and long-horizon error growth. -
Compare neural methods with numerical solvers and classical
system-identification methods. - Test whether models extrapolate to
unseen dynamical regimes rather than interpolate. - Study data
efficiency and uncertainty under sparse observations.

**Relevant venues** - Learning for Dynamics & Control (L4DC). - SIAM
CSE, SIAM UQ, SIAM DS, SIAM OPT. - NeurIPS, ICML, ICLR, AISTATS. -
Relevant physics and computational-science meetings, including APS
meetings and SC/ISC high-performance-computing venues.

## 12. Time-series, forecasting, and anomaly detection

**Scope** - Univariate and multivariate forecasting. - Long-horizon and
probabilistic forecasting. - Time-series representation learning and
foundation models. - Anomaly, event, and change-point detection. -
Irregularly sampled time series. - Missing-data imputation. -
Spatiotemporal forecasting and sensor fusion. - Healthcare, industrial,
energy, environmental, and financial time series.

**Potential angles** - Temporal distribution shift and regime changes. -
Cross-dataset and cross-domain transfer. - Leakage-free evaluation and
realistic rolling-origin testing. - Calibration and uncertainty for rare
events. - Robustness to missingness, irregular sampling, and sensor
failures. - Strong classical baselines versus recent foundation models.

**Relevant venues** - KDD, ICDM, SDM, AISTATS, NeurIPS, ICML, ICLR. -
IEEE MLSP, EUSIPCO, International Symposium on Forecasting (ISF), ITISE.

## 13. Remote sensing, agriculture, and geospatial AI

**Scope** - Satellite and aerial imagery. - Land-cover and land-use
classification. - Crop, yield, plant disease, and weed detection. -
Precision agriculture. - Multispectral and hyperspectral learning. -
Geographic adaptation and domain generalisation. - Change detection,
deforestation, and land degradation. - Flood, drought, and wildfire
monitoring. - Geospatial foundation models and GIS.

**Potential angles** - Cross-region, cross-season, and cross-sensor
generalisation. - Few-label learning in new geographic regions. -
Multimodal fusion of satellite, weather, and soil information. - Cloud,
atmospheric, and sensor-corruption robustness. - Evaluation under
realistic spatial splits rather than random image patches.

**Relevant venues** - IGARSS, ISPRS Congress, ACM SIGSPATIAL. - CVPR,
ICCV, ECCV, KDD. - GeoAI workshops and relevant Earth-observation
venues.

## 14. Climate, weather, and environmental ML

**Scope** - Weather forecasting and precipitation nowcasting. - Climate
modelling, downscaling, and extremes. - Air quality and atmospheric
science. - Hydrology, floods, and water resources. - Ocean and ecosystem
modelling. - Wildfire prediction and monitoring. - Biodiversity and
environmental sensors. - Renewable energy forecasting. - Climate risk
and Earth-system foundation models.

**Potential angles** - Rare-event metrics rather than average error
alone. - Regional and seasonal transfer. - Physical consistency and
uncertainty quantification. - Missing-observation robustness. -
Comparison with numerical weather and environmental models. - Evaluation
under climate non-stationarity.

**Relevant venues** - AGU Fall Meeting, EGU General Assembly, AMS Annual
Meeting. - IGARSS, SIAM CSE, NeurIPS, ICML. - AI-for-climate and
Earth-system workshops.

## 15. Industrial AI and engineering

**Scope** - Predictive maintenance and fault detection. -
Remaining-useful-life estimation. - Visual inspection and industrial
anomaly detection. - Sensor fusion and process monitoring. -
Manufacturing optimisation and digital twins. - Process control and
structural-health monitoring. - Non-destructive testing. - Semiconductor
manufacturing and equipment monitoring. - Energy systems and industrial
robotics.

**Potential angles** - Generalisation to unseen machines, factories, or
operating conditions. - Few-shot defect detection and rare-fault
evaluation. - Early-warning metrics and realistic alert costs. -
Cross-condition transfer and sensor drift. - Compare anomaly-detection
methods under controlled contamination.

**Relevant venues** - KDD, ICDM, ICRA, IROS, CASE, IEEE BigData. - PHM
Society conferences and specialist engineering venues. - NeurIPS/ICML
applied ML workshops.

## 16. Graph ML and network science

**Scope** - Graph neural networks and graph representation learning. -
Node classification and link prediction. - Heterogeneous and temporal
graphs. - Graph transformers and graph generation. - Graph anomaly
detection. - Knowledge graphs and graph retrieval. - Biological, social,
citation, and infrastructure networks. - Graph OOD generalisation and
graph foundation models.

**Potential angles** - Temporal and distribution-shift generalisation. -
Robustness to missing or noisy edges. - Graph versus sequence-based
modelling under controlled conditions. - Leakage in graph benchmarks. -
Graph retrieval and knowledge-grounded generation.

**Relevant venues** - NeurIPS, ICML, ICLR, KDD, WWW, WSDM, SDM, ICDM,
ASONAM. - Relevant graph-learning workshops.

## 17. Recommender systems and personalisation

**Scope** - Collaborative and content-based filtering. - Sequential and
session-based recommendation. - Graph and multimodal recommendation. -
Cold-start and few-shot personalisation. - Ranking, retrieval, and
reranking. - Diversity, novelty, and fairness. - Popularity bias and
long-tail recommendation. - Conversational recommendation. - Temporal
shift and offline evaluation.

**Potential angles** - Cold-start generalisation to new users or
items. - Popularity bias and long-tail coverage. - Temporal robustness
and changing preferences. - Offline metric reliability versus user
outcomes. - Fairness and diversity under realistic constraints.

**Relevant venues** - ACM RecSys, SIGIR, WSDM, KDD, WWW, CIKM, ECIR.

## 18. Speech and audio ML

**Scope** - Automatic speech recognition. - Low-resource and
multilingual speech. - Speech synthesis, enhancement, and translation. -
Speaker recognition and diarisation. - Emotion and paralinguistic
analysis. - Audio-event and environmental-sound detection. - Music
information retrieval. - Audio generation and audio-language models. -
Source separation and acoustic scene understanding.

**Potential angles** - Low-resource and cross-language generalisation. -
Robustness to noise, accents, microphones, and recording conditions. -
Speaker-independent evaluation. - Audio-language grounding and
hallucination. - Efficiency and calibration in speech systems.

**Relevant venues** - Interspeech, ICASSP, ASRU, SLT, ISMIR, DCASE, ACM
Multimedia, EUSIPCO.

## 19. Robotics and embodied AI

**Scope** - Robot perception and scene understanding. - Manipulation,
grasping, and navigation. - Planning and control. - Robot learning,
imitation learning, and reinforcement learning. - Simulation-to-reality
transfer. - Human-robot interaction. - Multi-robot systems. - Autonomous
vehicles and drones. - Vision-language-action models and embodied
foundation models.

**Potential angles** - Sim-to-real generalisation. - Task adaptation in
unfamiliar environments. - Failure recovery and safe fallback. - Sample
efficiency and data reuse. - Evaluation of embodied agents beyond
scripted demonstrations.

**Relevant venues** - ICRA, IROS, RSS, CoRL, HRI, AAMAS, ICAPS, CASE,
Humanoids.

## 20. Software engineering AI

**Scope** - Code generation, completion, and repository understanding. -
Coding agents and software-engineering agents. - Debugging and bug
localisation. - Program repair and patch generation. - Test generation
and test-suite quality. - Code review and defect prediction. -
Vulnerability detection and secure coding. - Program synthesis, static
analysis, and formal verification. - Software testing and maintenance.

**Potential angles** - Patch correctness rather than textual
similarity. - Generalisation across repositories and project types. -
Test quality and flaky-test handling. - Coding-agent recovery from
failed commands or tests. - Vulnerability detection under realistic data
splits. - Reproducibility of agent benchmarks.

**Relevant venues** - ICSE, FSE, ASE, ISSTA, MSR, SANER, ICPC. -
Programming languages/formal methods: PLDI, POPL, OOPSLA, CAV.

## 21. AI security, privacy, and trustworthy AI

**Scope** - Adversarial machine learning. - Data poisoning and
backdoors. - Model extraction and membership inference. - Differential
privacy and privacy-preserving learning. - Federated-learning
security. - Prompt injection and agent/tool security. - Fairness, bias,
and algorithmic auditing. - Explainability and interpretability. -
Safety evaluation and robustness. - Watermarking, provenance, and
content authenticity.

**Potential angles** - Realistic attack and defence evaluation across
models. - Privacy leakage under different access assumptions. -
Prompt-injection robustness in tool-using systems. - Fairness and
calibration under distribution shift. - Whether explanation methods are
stable and faithful.

**Relevant venues** - IEEE S&P, USENIX Security, ACM CCS, NDSS, PETS,
ESORICS, ASIACCS, RAID. - ML/AI: NeurIPS, ICML, ICLR, AIES.

## 22. Human-AI interaction

**Scope** - Human-agent collaboration and delegation. - Trust
calibration and appropriate reliance. - Explainable and interpretable
interfaces. - Decision support and human oversight. - Human evaluation
of AI systems. - Interactive and human-in-the-loop ML. - User modelling
and personalisation. - Accessibility and conversational interfaces. -
AI-assisted research and knowledge work.

**Potential angles** - When should an agent ask a person for help? - Do
explanations improve decisions or merely increase confidence? - How
should uncertainty be presented to users? - Compare human-only, AI-only,
and human-AI workflows. - Evaluate whether automation improves task
outcomes, not just speed.

**Relevant venues** - CHI, UIST, CSCW, IUI, DIS, ASSETS, HRI, AIES.

## 23. Financial, economic, and decision ML

**Scope** - Financial time-series and market-regime modelling. - Risk
modelling and fraud detection. - Credit scoring and default
prediction. - Portfolio optimisation and decision-making. - Causal
inference and treatment-effect estimation. - Decision-making under
uncertainty. - Algorithmic trading evaluation. - Computational economics
and market design.

**Potential angles** - Regime shifts and temporal generalisation. -
Leakage and survivorship bias in financial datasets. - Calibrated risk
estimates and decision-aware metrics. - Realistic backtesting with
transaction costs and constraints. - Robustness of models across markets
and time periods.

**Relevant venues** - ACM ICAIF, ACM EC, KDD, WSDM, NeurIPS, ICML,
AISTATS. - Domain-specific finance and econometrics journals/meetings.

## 24. AI for education and other scientific applications

**Scope** - Intelligent tutoring and personalised learning. - Automated
assessment, grading, and feedback. - Learning analytics and student
modelling. - AI for mathematics, theorem proving, and formal
reasoning. - AI for law, policy, and public services. - Computational
social science. - Astronomy and astrophysics. - Chemistry and materials
science. - Ecology, conservation, and biodiversity. - Archaeology and
digital humanities.

**Potential angles** - Measure actual learning outcomes rather than
answer quality alone. - Evaluate feedback correctness and usefulness. -
Test domain generalisation and expert-versus-model performance. - Study
human-AI collaboration in scientific workflows. - Build reproducible
benchmarks for specialist scientific tasks.

**Relevant venues** - Education: AIED, EDM, LAK. - General AI: AAAI,
IJCAI, NeurIPS, ICML. - Science-specific conferences and AI-for-science
workshops.

------------------------------------------------------------------------

# Part II --- Conference and venue master list

The following is a cross-domain discovery inventory. Venue fit depends
on the actual contribution and community; do not treat every venue as
equally selective or interchangeable.

## General AI and machine learning

-   NeurIPS --- Conference on Neural Information Processing Systems
-   ICML --- International Conference on Machine Learning
-   ICLR --- International Conference on Learning Representations
-   AAAI --- AAAI Conference on Artificial Intelligence
-   IJCAI --- International Joint Conference on Artificial Intelligence
-   AISTATS --- International Conference on Artificial Intelligence and
    Statistics
-   UAI --- Conference on Uncertainty in Artificial Intelligence
-   ECAI --- European Conference on Artificial Intelligence
-   ACML --- Asian Conference on Machine Learning
-   IJCNN --- International Joint Conference on Neural Networks
-   COLT --- Conference on Learning Theory
-   ALT --- Algorithmic Learning Theory

## NLP, LLMs, information retrieval, and web

-   ACL --- Annual Meeting of the Association for Computational
    Linguistics
-   EMNLP --- Conference on Empirical Methods in Natural Language
    Processing
-   NAACL --- Annual Conference of the North American Chapter of the ACL
-   EACL --- Conference of the European Chapter of the ACL
-   COLING --- International Conference on Computational Linguistics
-   COLM --- Conference on Language Modeling
-   AACL --- Asia-Pacific Chapter of the ACL conference
-   CoNLL --- Conference on Computational Natural Language Learning
-   SIGIR --- ACM SIGIR Conference on Research and Development in
    Information Retrieval
-   WSDM --- ACM International Conference on Web Search and Data Mining
-   CIKM --- ACM International Conference on Information and Knowledge
    Management
-   ECIR --- European Conference on Information Retrieval
-   ICTIR --- ACM International Conference on the Theory of Information
    Retrieval
-   The Web Conference (WWW)
-   CLEF --- Conference and Labs of the Evaluation Forum
-   SIGDIAL --- Meeting of the Special Interest Group on Discourse and
    Dialogue

## Computer vision, multimedia, and documents

-   CVPR --- IEEE/CVF Conference on Computer Vision and Pattern
    Recognition
-   ICCV --- IEEE/CVF International Conference on Computer Vision
-   ECCV --- European Conference on Computer Vision
-   WACV --- IEEE/CVF Winter Conference on Applications of Computer
    Vision
-   BMVC --- British Machine Vision Conference
-   ACCV --- Asian Conference on Computer Vision
-   3DV --- International Conference on 3D Vision
-   ICPR --- International Conference on Pattern Recognition
-   ICIP --- IEEE International Conference on Image Processing
-   ACM Multimedia
-   ICME --- IEEE International Conference on Multimedia and Expo
-   ICDAR --- International Conference on Document Analysis and
    Recognition
-   DAS --- International Workshop on Document Analysis Systems
-   DocEng --- ACM Symposium on Document Engineering

## Bioinformatics and computational biology

-   ISMB --- Intelligent Systems for Molecular Biology
-   RECOMB --- Research in Computational Molecular Biology
-   ECCB --- European Conference on Computational Biology
-   PSB --- Pacific Symposium on Biocomputing
-   BIBM --- IEEE International Conference on Bioinformatics and
    Biomedicine
-   ACM-BCB --- ACM Conference on Bioinformatics, Computational Biology,
    and Health Informatics
-   APBC --- Asia Pacific Bioinformatics Conference
-   GIW --- Genome Informatics Workshop
-   ISBRA --- International Symposium on Bioinformatics Research and
    Applications
-   MLCB --- Machine Learning in Computational Biology workshop
-   HiCOMB --- Workshop on High Performance Computational Biology
-   NetBio --- Network Biology workshop

## Medical AI and health

-   MICCAI --- Medical Image Computing and Computer Assisted
    Intervention
-   MIDL --- Medical Imaging with Deep Learning
-   ML4H --- Machine Learning for Health
-   CHIL --- ACM Conference on Health, Inference, and Learning
-   ISBI --- IEEE International Symposium on Biomedical Imaging
-   IEEE BHI --- IEEE-EMBS International Conference on Biomedical and
    Health Informatics
-   IEEE EMBC --- IEEE Engineering in Medicine and Biology Conference
-   AMIA Annual Symposium
-   SPIE Medical Imaging
-   MedInfo --- World Congress on Medical and Health Informatics

## Neuroscience and neural computation

-   COSYNE --- Computational and Systems Neuroscience
-   CCN --- Cognitive Computational Neuroscience
-   CNS --- Computational Neuroscience Meeting
-   Bernstein Conference
-   SfN --- Society for Neuroscience annual meeting

## Scientific ML, applied mathematics, physics, and HPC

-   L4DC --- Learning for Dynamics and Control
-   SIAM CSE --- SIAM Conference on Computational Science and
    Engineering
-   SIAM UQ --- SIAM Conference on Uncertainty Quantification
-   SIAM DS --- SIAM Conference on Applications of Dynamical Systems
-   SIAM OPT --- SIAM Conference on Optimization
-   APS March Meeting
-   APS Division of Atomic, Molecular and Optical Physics (DAMOP)
    meeting
-   SC --- International Conference for High Performance Computing,
    Networking, Storage, and Analysis
-   ISC High Performance

## Data mining, databases, and recommender systems

-   KDD --- ACM SIGKDD Conference on Knowledge Discovery and Data Mining
-   ICDM --- IEEE International Conference on Data Mining
-   SDM --- SIAM International Conference on Data Mining
-   ECML PKDD --- European Conference on Machine Learning and Principles
    and Practice of Knowledge Discovery in Databases
-   PAKDD --- Pacific-Asia Conference on Knowledge Discovery and Data
    Mining
-   RecSys --- ACM Conference on Recommender Systems
-   ASONAM --- IEEE/ACM International Conference on Advances in Social
    Networks Analysis and Mining
-   VLDB --- International Conference on Very Large Data Bases
-   SIGMOD --- ACM SIGMOD/PODS Conference
-   ICDE --- IEEE International Conference on Data Engineering
-   EDBT --- International Conference on Extending Database Technology

## Robotics, planning, and embodied AI

-   ICRA --- IEEE International Conference on Robotics and Automation
-   IROS --- IEEE/RSJ International Conference on Intelligent Robots and
    Systems
-   RSS --- Robotics: Science and Systems
-   CoRL --- Conference on Robot Learning
-   HRI --- ACM/IEEE International Conference on Human-Robot Interaction
-   AAMAS --- International Conference on Autonomous Agents and
    Multiagent Systems
-   ICAPS --- International Conference on Automated Planning and
    Scheduling
-   CASE --- IEEE International Conference on Automation Science and
    Engineering
-   IEEE-RAS Humanoids

## Speech and audio

-   Interspeech
-   ICASSP --- IEEE International Conference on Acoustics, Speech and
    Signal Processing
-   ASRU --- IEEE Automatic Speech Recognition and Understanding
    Workshop
-   SLT --- IEEE Spoken Language Technology Workshop
-   ISMIR --- International Society for Music Information Retrieval
    Conference
-   DCASE --- Detection and Classification of Acoustic Scenes and Events
    workshop/challenge
-   EUSIPCO --- European Signal Processing Conference

## Climate, geospatial, and Earth observation

-   IGARSS --- IEEE International Geoscience and Remote Sensing
    Symposium
-   ISPRS Congress
-   ACM SIGSPATIAL
-   AGU Fall Meeting
-   EGU General Assembly
-   AMS Annual Meeting

## Software engineering and programming languages

-   ICSE --- International Conference on Software Engineering
-   FSE --- ACM International Conference on the Foundations of Software
    Engineering
-   ASE --- IEEE/ACM International Conference on Automated Software
    Engineering
-   ISSTA --- ACM SIGSOFT International Symposium on Software Testing
    and Analysis
-   MSR --- International Conference on Mining Software Repositories
-   SANER --- IEEE International Conference on Software Analysis,
    Evolution and Reengineering
-   ICPC --- IEEE/ACM International Conference on Program Comprehension
-   PLDI --- ACM SIGPLAN Conference on Programming Language Design and
    Implementation
-   POPL --- ACM SIGPLAN Symposium on Principles of Programming
    Languages
-   OOPSLA --- ACM SIGPLAN Conference on Object-Oriented Programming,
    Systems, Languages, and Applications
-   CAV --- International Conference on Computer Aided Verification

## ML systems and computer architecture

-   MLSys --- Conference on Machine Learning and Systems
-   EuroMLSys --- European Conference on Machine Learning and Systems
-   OSDI --- USENIX Symposium on Operating Systems Design and
    Implementation
-   SOSP --- ACM Symposium on Operating Systems Principles
-   EuroSys --- European Conference on Computer Systems
-   ASPLOS --- ACM International Conference on Architectural Support for
    Programming Languages and Operating Systems
-   ISCA --- ACM/IEEE International Symposium on Computer Architecture
-   MICRO --- IEEE/ACM International Symposium on Microarchitecture
-   HPCA --- IEEE International Symposium on High-Performance Computer
    Architecture
-   USENIX ATC --- USENIX Annual Technical Conference

## Security, privacy, and trustworthy AI

-   IEEE S&P --- IEEE Symposium on Security and Privacy
-   USENIX Security Symposium
-   ACM CCS --- ACM Conference on Computer and Communications Security
-   NDSS --- Network and Distributed System Security Symposium
-   PETS --- Privacy Enhancing Technologies Symposium
-   ESORICS --- European Symposium on Research in Computer Security
-   ASIACCS --- ACM Asia Conference on Computer and Communications
    Security
-   RAID --- International Symposium on Research in Attacks, Intrusions
    and Defenses
-   AIES --- AAAI/ACM Conference on AI, Ethics, and Society

## HCI and education

-   CHI --- ACM Conference on Human Factors in Computing Systems
-   UIST --- ACM Symposium on User Interface Software and Technology
-   CSCW --- ACM Conference on Computer-Supported Cooperative Work and
    Social Computing
-   IUI --- ACM International Conference on Intelligent User Interfaces
-   DIS --- ACM Designing Interactive Systems Conference
-   ASSETS --- ACM SIGACCESS Conference on Computers and Accessibility
-   AIED --- International Conference on Artificial Intelligence in
    Education
-   EDM --- International Conference on Educational Data Mining
-   LAK --- International Conference on Learning Analytics and Knowledge

------------------------------------------------------------------------

# Part III --- Journals worth monitoring

Journals can be suitable for substantial, carefully validated work, but
they are not automatically easier or faster than conferences. Check
scope, review model, publication timelines, and article types before
targeting one.

  -----------------------------------------------------------------------
  Area                                Journals
  ----------------------------------- -----------------------------------
  General ML                          Journal of Machine Learning
                                      Research (JMLR); Transactions on
                                      Machine Learning Research (TMLR);
                                      Machine Learning

  General AI                          Artificial Intelligence; Journal of
                                      Artificial Intelligence Research
                                      (JAIR)

  NLP                                 Transactions of the ACL (TACL);
                                      Computational Linguistics

  Computer vision                     IEEE TPAMI; International Journal
                                      of Computer Vision (IJCV)

  Bioinformatics                      Bioinformatics; PLOS Computational
                                      Biology; Briefings in
                                      Bioinformatics

  Medical AI                          Medical Image Analysis; IEEE
                                      Transactions on Medical Imaging;
                                      npj Digital Medicine

  Neuroscience                        Journal of Computational
                                      Neuroscience; Neural Computation

  Scientific ML                       SIAM Journal on Scientific
                                      Computing; Journal of Computational
                                      Physics

  Data mining                         ACM TKDD; IEEE TKDE

  Information retrieval               ACM TOIS; Information Processing &
                                      Management

  Robotics                            IEEE Transactions on Robotics; IEEE
                                      Robotics and Automation Letters
                                      (RA-L)

  Time-series/signal processing       IEEE Transactions on Signal
                                      Processing; IEEE TNNLS

  Remote sensing                      IEEE Transactions on Geoscience and
                                      Remote Sensing; ISPRS Journal of
                                      Photogrammetry and Remote Sensing

  Chemistry/materials                 Journal of Chemical Information and
                                      Modeling; npj Computational
                                      Materials

  Software engineering                IEEE Transactions on Software
                                      Engineering; ACM TOSEM

  Security                            IEEE Transactions on Dependable and
                                      Secure Computing; ACM TOPS
  -----------------------------------------------------------------------

------------------------------------------------------------------------

# Part IV --- Suggested monitoring priorities

## A. AI-focused stream

Preserve this allocation as a dedicated AI/LLM monitoring stream:

  Research area                      Monitoring weight
  -------------------------------- -------------------
  LLM evaluation and reliability                   20%
  RAG and retrieval                                18%
  Agents and tool use                              18%
  Data-centric AI                                  15%
  Efficient inference                              12%
  Multimodal/document AI                           12%
  Other emerging AI areas                           5%
  **Total**                                   **100%**

## B. Applied and scientific ML stream

A separate suggested allocation for applied/scientific research
discovery:

  Research area                                Monitoring weight
  ------------------------------------------ -------------------
  Medical AI and healthcare                                  15%
  Bioinformatics and computational biology                   17%
  Drug discovery and molecular ML                            10%
  Neuroscience and neural modelling                          12%
  Scientific ML and dynamical systems                        17%
  Time-series and forecasting                                12%
  Remote sensing and geospatial AI                            7%
  Climate and environmental ML                                5%
  Industrial ML                                               5%
  **Total**                                             **100%**

These are attention-allocation weights, not estimates of publication
probability. Rebalance them as evidence, mentorship, data access, and
project progress become clearer.

## C. Conference monitoring tiers

### Tier 1 --- monitor every new paper and proceedings release

-   NeurIPS
-   ICML
-   ICLR
-   ACL
-   EMNLP
-   COLM
-   AAAI
-   CVPR
-   KDD
-   SIGIR
-   ISMB
-   RECOMB
-   MICCAI
-   MIDL
-   MLSys

### Tier 2 --- monitor proceedings and filter by relevant subdomains

-   NAACL
-   EACL
-   IJCAI
-   AISTATS
-   UAI
-   ICCV
-   ECCV
-   WSDM
-   CIKM
-   ECCB
-   PSB
-   BIBM
-   CoRL
-   ICRA
-   IROS
-   L4DC
-   ICDM
-   RecSys

### Tier 3 --- specialist and workshop discovery

-   MLCB
-   ML4H
-   CHIL
-   COSYNE
-   CCN
-   IGARSS
-   SIGSPATIAL
-   Interspeech
-   ICASSP
-   ICSE
-   FSE
-   AAMAS
-   CHI
-   Relevant workshops colocated with major conferences

**Workshop note:** workshops are valuable for emerging questions,
early-stage work, and community discovery. Their review standards and
archival status vary. Track them separately from main-conference
proceedings.

------------------------------------------------------------------------

# Part V --- What is realistically approachable for an undergraduate?

## Strong starting categories

These areas often allow meaningful contributions through careful
evaluation, robustness studies, data analysis, and controlled
experiments:

1.  LLM evaluation and reliability.
2.  RAG and retrieval evaluation.
3.  Agent/tool-use evaluation and failure recovery.
4.  Data quality, leakage, and data-centric experiments.
5.  Time-series forecasting and anomaly detection.
6.  Medical-imaging robustness and cross-domain generalisation.
7.  Single-cell bioinformatics and cross-dataset evaluation.
8.  Molecular-property prediction with strict scaffold splits.
9.  Neural data modelling and neuroscience applications.
10. Applied scientific ML and dynamical-system evaluation.
11. Document intelligence and multimodal grounding.
12. Industrial anomaly detection.

These are not guaranteed publication routes. Access to a good dataset, a
strong supervisor, a well-defined evaluation protocol, and a clear
contribution can matter more than the broad domain.

## Higher-barrier areas for a first independent project

Keep these in the monitoring map, but approach them with appropriate
mentorship and preparation: - Theoretical deep learning and new
generalisation theory. - New optimisation theory. - Advanced statistical
learning theory. - New neural-architecture theory. - Quantum machine
learning. - Novel molecular simulation methods. - Large-scale
foundation-model pretraining. - New robotics hardware, control systems,
or physical platforms.

A project in one of these areas may still be feasible if it is narrowly
scoped, but the mathematical, engineering, compute, or experimental
burden is often substantially higher.

## Contribution types worth actively searching for

-   New evaluation protocols or carefully designed benchmarks.
-   Robustness and failure-mode analysis.
-   Distribution-shift and generalisation studies.
-   Data quality, contamination, leakage, and reproducibility analysis.
-   Controlled comparisons of established methods in an under-tested
    setting.
-   Scientific applications with a meaningful methodological question.
-   Better measurement, diagnostics, or uncertainty analysis.
-   Resource-aware methods with a demonstrated quality-cost benefit.

## How to turn a broad topic into a research question

**Too broad:** "Can transformers improve time-series forecasting?"

**More researchable:** "Do pretrained time-series models generalise
better than supervised baselines when test data contain temporal regimes
absent from training?"

**Too broad:** "Can GNNs predict molecular properties?"

**More researchable:** "How much does molecular-property prediction
degrade on chemical scaffolds absent from training, and can uncertainty
estimates identify these failures?"

**Too broad:** "Can agents use tools better?"

**More researchable:** "How do tool-using agents recover when API
schemas change during a multi-step task, under a fixed interaction
budget?"

**Too broad:** "Can RAG answer scientific questions?"

**More researchable:** "How does retrieval noise and contradictory
evidence affect claim-level citation faithfulness in scientific-paper
question answering?"

------------------------------------------------------------------------

# Part VI --- A practical literature-monitoring workflow

For every candidate paper, capture: - Title, authors, year, venue,
DOI/arXiv ID, and source URL. - Primary domain and subdomain. - Problem
and motivation. - Main contribution and claimed novelty. - Method,
assumptions, and limitations. - Dataset, split strategy, baselines, and
metrics. - Compute requirements and implementation availability. -
Failure cases, ablations, and reproducibility details. - Author-stated
future work, clearly distinguished from your own inference. - Related
and potentially contradictory papers.

For every potential research opportunity, record: - Research question
and falsifiable hypothesis. - Closest prior work and what differs. -
Evidence supporting the gap. - Dataset access and licensing. - Baselines
and evaluation metrics. - Compute and implementation estimate. -
Mathematical prerequisites. - Main risks and likely confounders. - A
small pilot experiment that could disprove the idea quickly.

**Novelty warning:** a language model failing to retrieve a similar
paper is not evidence that an idea is novel. Search synonyms, adjacent
terminology, older work, workshop papers, preprints, and related
application communities. Label machine-generated suggestions as
*potential gaps requiring manual novelty verification* until a careful
literature search and expert review support them.

------------------------------------------------------------------------

# Part VII --- Literature and data discovery sources

## General scholarly metadata and papers

-   OpenReview: https://docs.openreview.net/
-   OpenAlex: https://docs.openalex.org/
-   Semantic Scholar API: https://api.semanticscholar.org/api-docs/
-   Crossref REST API:
    https://www.crossref.org/documentation/retrieve-metadata/rest-api/
-   arXiv API: https://info.arxiv.org/help/api/index.html
-   DBLP: https://dblp.org/
-   ACL Anthology: https://aclanthology.org/
-   PMLR proceedings: https://proceedings.mlr.press/
-   CVF Open Access: https://openaccess.thecvf.com/
-   NeurIPS proceedings: https://proceedings.neurips.cc/
-   AAAI proceedings: https://ojs.aaai.org/

## Biology and health data

-   PubMed E-utilities: https://www.ncbi.nlm.nih.gov/books/NBK25501/
-   Europe PMC REST: https://www.ebi.ac.uk/europepmc/webservices/rest/
-   GEO: https://www.ncbi.nlm.nih.gov/geo/info/geo_paccess.html
-   UniProt: https://www.uniprot.org/api-documentation
-   RCSB Protein Data Bank:
    https://www2.rcsb.org/docs/programmatic-access/web-apis-overview
-   CELLxGENE Census: https://cellxgene-census.readthedocs.io/
-   ChEMBL: https://www.ebi.ac.uk/chembl/
-   PubChem: https://pubchem.ncbi.nlm.nih.gov/
-   PhysioNet: https://physionet.org/
-   OpenNeuro: https://openneuro.org/
-   DANDI: https://dandiarchive.org/
-   Allen Brain Map: https://portal.brain-map.org/

## Earth, climate, and materials

-   Materials Project: https://materialsproject.org/
-   Google Earth Engine: https://earthengine.google.com/
-   Copernicus Data Space: https://dataspace.copernicus.eu/
-   NASA Earthdata: https://www.earthdata.nasa.gov/
-   ISRO Bhuvan: https://bhuvan.nrsc.gov.in/

------------------------------------------------------------------------

# Final guidance

Use this document as a **coverage map**, not a checklist that must all
be researched at once. Start with a few domains where you can access
data, baselines, and mentorship; monitor the rest lightly for
transferable ideas. The most promising undergraduate project is usually
not the broadest or most fashionable topic. It is a narrow question with
a clear failure mode, a credible comparison, and evidence that can be
collected within the available time and compute.
