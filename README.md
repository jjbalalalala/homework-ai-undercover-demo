# 🕵️ Multi-Agent Who is Undercover / AI 谁是卧底

> 一个基于大语言模型（LLM）的轻量级单文件《谁是卧底》游戏模拟，展示了多智能体协作与对抗的工作流。
>
## 📖 Project Overview

This project demonstrates a **Multi-Agent System (MAS)** workflow where AI agents play the game "Who is Undercover" (similar to Spyfall) without human intervention.
The system orchestrates 5 autonomous agents (4 Civilians, 1 Undercover) to engage in natural language reasoning, deception, and voting consensus.

## ✨ Key Features (核心特性)

- **🤖 Autonomous Agents (自主智能体)**: Each player is an independent agent with its own role, memory, and reasoning logic using LLMs (OpenAI/DeepSeek).
  每个玩家都是独立的智能体，拥有独立的身份、记忆和推理逻辑。
- **🔄 Automated Workflow (自动化工作流)**: A centralized engine manages the game loop: `Kickoff` -> `Statement` -> `Voting` -> `Elimination`.
  由中央引擎管理完整的游戏循环：发牌 -> 发言 -> 投票 -> 淘汰。
- **🧠 Chain of Thought (思维链)**: Agents use different prompt strategies based on their hidden roles (Civilian vs. Undercover).
  智能体根据隐藏身份（平民或卧底）采用不同的思维链策略。
- **🎨 Visualized Output (可视化输出)**: Color-coded terminal output for clear observation of the game progress.
  终端带有颜色高亮，便于清晰地观察游戏进程。

## 🛠️ Requirements (环境要求)

- Python 3.8+
- An API Key for LLM (OpenAI, DeepSeek, or AWS Bedrock via OpenAI-compatible endpoint)

## 🚀 Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure Environment 
Create a `.env` file in the project root with your API key and model settings:
```Ini
# 必填
OPENAI_API_KEY=sk-your_api_key_here
# if you choose DeepSeek
OPENAI_BASE_URL=https://api.deepseek.com
MODEL_NAME=deepseek-chat
```
### 3. Run the Game
```bash
python undercover.py
```

## 📂 Project Structure

- Kickoff Phase (启动阶段):
Host Agent generates a word pair (e.g., "Motorcycle" vs. "E-Bike").
Roles are assigned randomly.
- Statement Phase (发言阶段):
Agents analyze previous history.
Civilians: Describe consistently but vaguely.
Undercover: Analyze context to infer the majority word and blend in.
- Voting Phase (投票阶段):
Agents identify the outlier based on logic inconsistencies.
- Elimination (淘汰阶段):
The player with the most votes is eliminated. Game continues until a win condition is met.


Acknowledgement / Credits
This project is a simplified, single-file refactoring based on the logic and prompts from the original repository by bekingcn (https://github.com/bekingcn/gpt-who-is-the-undercover). The goal was to adapt the multi-agent logic into a linear workflow for educational demonstration.