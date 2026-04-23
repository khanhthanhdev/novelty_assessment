# Overall Pipeline (Mermaid)

```mermaid
%%{init: {'theme': 'base', 'themeVariables': { 'primaryColor': '#2C3E50', 'primaryBorderColor': '#1A252F', 'lineColor': '#34495E', 'secondBkgColor': '#3498DB', 'tertiaryColor': '#ECF0F1', 'fontFamily': 'arial'}}}%%
flowchart LR
    %% Inputs
    PRT[Peer Review Text]
    PT[Paper Text]
    
    classDef inputNode fill:#BDD7EE,stroke:#4472C4,stroke-width:1.5px,color:#1F4E78,font-weight:bold
    classDef phase fill:#F4CCCC,stroke:#C5504A,stroke-width:1.5px,color:#5C3936,font-weight:bold
    classDef dataStore fill:#C6E0B4,stroke:#70AD47,stroke-width:1.5px,color:#375623,font-weight:bold
    classDef branch fill:#E2D5F1,stroke:#7030A0,stroke-width:1.5px,color:#3D1F52,font-weight:bold
    classDef process fill:#FCE4D6,stroke:#E65100,stroke-width:1.5px,color:#804020,font-weight:bold
    classDef decision fill:#D1EBF0,stroke:#4472C4,stroke-width:1.5px,color:#1F4E78,font-weight:bold
    classDef metric fill:#DFE8F1,stroke:#203864,stroke-width:1.5px,color:#203864,font-weight:bold

    %% PHASE 1
    subgraph Phase1[PHASE 1: Preprocessing & Segmentation]
        direction TB
        ES["Extract Sections<br/>- Summary<br/>- Strength<br/>- Weaknesses<br/>- Question"]
        ADU_Ext["LLM Extraction<br/>Argument Discourse Units Extraction"]
        ARC_Ext["LLM Extraction<br/>Atomic Review Comments Extraction"]
        Flaw_Ext["LLM-based Flaw Extraction<br/>Flaw Arguments Extraction"]
        Claim_Ext["LLM Extraction<br/>Claims Extraction"]
        Contrib_Ext["LLM Extraction<br/>Contributions Extraction"]

        PRT --> ES
        ES --> ADU_Ext
        ES --> ARC_Ext
        ES --> Flaw_Ext
        ES --> Claim_Ext
        PT --> Contrib_Ext
    end

    %% Intermediate stores
    ADU_DS[(ADUs)]
    Flaw_DS1[(Flaw Arguments)]
    Flaw_DS2[(Flaw Arguments)]
    RevSec_DS[("Review Section<br/>- Novelty claims<br/>- All citations")]
    PapSec_DS[("Paper Section<br/>- core task<br/>- contributions")]
    PapContent[("Paper Content<br/>Abstract + Introduction")]

    ADU_Ext --> ADU_DS
    ARC_Ext --> Flaw_DS1
    Flaw_Ext --> Flaw_DS2
    Claim_Ext --> RevSec_DS
    Contrib_Ext --> PapSec_DS
    PT --> PapContent

    %% Branch 1
    subgraph Branch1["(1) Depth of Analysis"]
        direction TB
        subgraph P2B1[PHASE 2: Argument Classification]
            direction TB
            ClassRole["Classify Role<br/>Claim / Premise"]
            ClassAsp["Classify Aspect<br/>Novelty / Methodology / Experiment / Clarity"]
            ClassRole --- ClassAsp
        end
        Dec1{"Is Role = Premise?"}
        subgraph P3B1[PHASE 3: Evidence Grounding Score]
            LLMJ1["LLM Judge<br/>Evaluate Depth<br/>- Level 0: Vague / Generic<br/>- Level 1: Internal Grounding<br/>- Level 2: External Grounding"]
        end
        Met1["Metric<br/>Depth of Analysis Score"]

        ADU_DS --> P2B1
        P2B1 --> Dec1
        Dec1 -- Yes --> P3B1
        P3B1 --> Met1
    end

    %% Branch 2
    subgraph Branch2["(2) Multi-dimensional Constructiveness"]
        direction TB
        subgraph P2B2[PHASE 2: Constructiveness Dimension Scoring]
            LLMJ2["LLM Judge<br/>Atomic Review Comment Scoring (Score 0-2)<br/>Dimension 1: Actionability<br/>Dimension 2: Specificity<br/>Dimension 3: Justification Quality<br/>Dimension 4: Solution Orientation<br/>Dimension 5: Tone & Professionalism"]
        end
        Met2["Metric<br/>Constructiveness Score"]

        Flaw_DS1 --> P2B2
        P2B2 --> Met2
    end

    %% Branch 3
    subgraph Branch3["(3) Flaw Identification & Prioritization of Major Issues"]
        direction TB
        subgraph P2B3[PHASE 2: Flaw Verification & Severity]
            direction LR
            Dec2{"Is Flaw = Valid?"}
            LLMJ3["LLM Judge<br/>Assign severity level<br/>Critical / Minor / None"]
            Dec2 -- Yes --> LLMJ3
        end
        Align["Align with Review & Assess<br/>Prioritization"]
        Met3A["Metric<br/>Flaw Identification Score"]
        Met3B["Metric<br/>Critique Prioritization Score"]

        Flaw_DS2 --> Dec2
        LLMJ3 --> Met3A
        Dec2 -- Yes --> Align
        Align --> Met3B
    end

    %% Branch 4
    subgraph Branch4["(4) Novelty Assessment"]
        direction TB
        subgraph P2B4[PHASE 2: Targeted Literature Retrieval]
            direction LR
            BQ["Build Queries<br/>Q = core task + contribution"]
            API["Semantic Scholar API<br/>Top-K per query (K=10)"]
            BQ --> API
        end
        CandPool[("Candidate Pool<br/>- ID<br/>- Title<br/>- Abstract")]

        subgraph P3B4[PHASE 3: Automated Review Verification]
            direction LR
            PWM["Pair-wise Matching<br/>Claim-Candidate"]
            LLMJ4["LLM Judge<br/>Classify score per pair"]
            PWM --> LLMJ4
        end

        Met4["Metric<br/>Novelty Grounding Score"]

        PapSec_DS --> BQ
        API --> CandPool
        RevSec_DS --> P3B4
        CandPool --> P3B4
        PapContent --> P3B4
        P3B4 --> Met4
    end
    
    %% Apply styles
    class PRT,PT inputNode
    class Phase1,P2B1,P2B2,P2B3,P2B4,P3B1,P3B4 phase
    class ADU_DS,Flaw_DS1,Flaw_DS2,RevSec_DS,PapSec_DS,PapContent,CandPool dataStore
    class Branch1,Branch2,Branch3,Branch4 branch
    class ES,ADU_Ext,ARC_Ext,Flaw_Ext,Claim_Ext,Contrib_Ext,ClassRole,ClassAsp,LLMJ1,LLMJ2,LLMJ3,LLMJ4,BQ,API,PWM process
    class Dec1,Dec2 decision
    class Met1,Met2,Met3A,Met3B,Met4 metric
```
