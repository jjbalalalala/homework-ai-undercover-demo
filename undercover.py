# --- START OF FILE undercover.py ---
import os
import json
import random
import time
from typing import List, Dict
from dotenv import load_dotenv
from openai import OpenAI
import colorama
from colorama import Fore, Style

# 初始化颜色
colorama.init(autoreset=True)

# 加载环境变量
load_dotenv()

# ==========================================
# 1. 配置部分 (Configuration)
# ==========================================
class GameConfig:
    # 如果你有 AWS Bedrock 或者 DeepSeek，可以在这里修改 base_url
    # 默认使用 OpenAI 格式
    API_KEY = os.getenv("OPENAI_API_KEY") 
    BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
    MODEL_NAME = os.getenv("MODEL_NAME", "gpt-3.5-turbo") # 或者 gpt-4, deepseek-chat
    
    PLAYER_NUM = 5       # 玩家总数
    UNDERCOVER_NUM = 1   # 卧底数量
    MAX_ROUNDS = 10      # 最大回合数

# ==========================================
# 2. 提示词 (Prompts - 来自 zhprompts.py)
# ==========================================
PROMPT_GAME_DESC = """
游戏：谁是卧底
规则：
1. 选择一对词语，平民拿到相同词语，卧底拿到不同词语。
2. 玩家轮流描述词语，不能太直白，也不能说谎（除非你是卧底为了伪装）。
3. 每轮描述后投票，票数最高被淘汰。
"""

PROMPT_PLAYER_STATEMENT = """
你是"谁是卧底"游戏的高级玩家。
{game_desc}

本轮已完成的陈述：
{history}

你是玩家 {player_id}。
你的词语是：【{word}】。

请对你的词语做出一句陈述。
策略建议：
- 平民：描述要微妙，不要太直白，寻找队友。
- 卧底：观察他人，混淆视听，假装自己也是平民词。

要求：仅输出一句话陈述，不要包含"我的词是"等前缀。
"""

PROMPT_PLAYER_VOTE = """
你是"谁是卧底"游戏的高级玩家。
{game_desc}

本轮所有的陈述：
{history}

你是玩家 {player_id}。
你的词语是：【{word}】。

请分析谁是卧底并投票。
- 平民：找出描述不一致的人。
- 卧底：跟随大流，避免自己被投。

请返回JSON格式：
{{
    "vote": 目标玩家ID(整数),
    "reason": "简短的中文理由"
}}
仅返回JSON，不要其他废话。
"""

PROMPT_HOST_GEN_WORDS = """
你是游戏主持人。请生成一对中文词语用于"谁是卧底"。
一个是平民词，一个是卧底词。两词应当相似但不相同。
例如：[摩托车, 电动车], [甄子丹, 李连杰]。

请返回JSON格式：
{{
    "innocent_word": "平民词",
    "undercover_word": "卧底词"
}}
"""

# ==========================================
# 3. AI 代理类 (Agent System)
# ==========================================
class AIAgent:
    def __init__(self, player_id: int, client: OpenAI):
        self.id = player_id
        self.client = client
        self.role = ""     # "civilian" or "undercover"
        self.word = ""
        self.is_alive = True
        self.memory = []   # 简单的记忆

    def set_role(self, role, word):
        self.role = role
        self.word = word

    def _call_llm(self, prompt):
        try:
            response = self.client.chat.completions.create(
                model=GameConfig.MODEL_NAME,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.8
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            print(Fore.RED + f"Error calling LLM for Player {self.id}: {e}")
            return "..."

    def speak(self, history_text):
        prompt = PROMPT_PLAYER_STATEMENT.format(
            game_desc=PROMPT_GAME_DESC,
            history=history_text,
            player_id=self.id,
            word=self.word
        )
        statement = self._call_llm(prompt)
        # 清理一下可能多余的引号
        return statement.replace('"', '').replace("'", "")

    def vote(self, history_text, alive_players):
        prompt = PROMPT_PLAYER_VOTE.format(
            game_desc=PROMPT_GAME_DESC,
            history=history_text,
            player_id=self.id,
            word=self.word
        )
        response = self._call_llm(prompt)
        
        # 解析JSON
        try:
            # 简单的清洗，防止LLM返回 ```json ... ```
            clean_json = response.replace("```json", "").replace("```", "").strip()
            data = json.loads(clean_json)
            target = int(data.get("vote"))
            reason = data.get("reason")
            
            # 如果投了死人或自己，随机改票给活人（防止程序崩溃）
            if target not in alive_players or target == self.id:
                target = random.choice([p for p in alive_players if p != self.id])
                
            return target, reason
        except:
            # 容错处理
            target = random.choice([p for p in alive_players if p != self.id])
            return target, "直觉告诉我选他"

# ==========================================
# 4. 游戏主逻辑 (Workflow Manager)
# ==========================================
class UndercoverGame:
    def __init__(self):
        print(Fore.CYAN + "Initializing Game Engine...")
        if not GameConfig.API_KEY:
            print(Fore.RED + "Error: API KEY not found. Please set OPENAI_API_KEY in .env")
            exit()
            
        self.client = OpenAI(api_key=GameConfig.API_KEY, base_url=GameConfig.BASE_URL)
        self.players = [AIAgent(i, self.client) for i in range(GameConfig.PLAYER_NUM)]
        self.round_history = []
    
    def kickoff(self):
        print(Fore.YELLOW + "\n🎲 正在生成游戏词汇...")
        # 简单起见，如果LLM生成失败，使用备用词库
        try:
            response = self.client.chat.completions.create(
                model=GameConfig.MODEL_NAME,
                messages=[{"role": "user", "content": PROMPT_HOST_GEN_WORDS}]
            )
            content = response.choices[0].message.content.replace("```json", "").replace("```", "").strip()
            words_data = json.loads(content)
            innocent_word = words_data["innocent_word"]
            undercover_word = words_data["undercover_word"]
        except:
            print(Fore.RED + "AI生成词汇失败，使用默认词汇。")
            innocent_word = "眼镜"
            undercover_word = "墨镜"

        # 分配角色
        u_indices = random.sample(range(GameConfig.PLAYER_NUM), GameConfig.UNDERCOVER_NUM)
        
        print(Fore.GREEN + f"=================================")
        print(Fore.GREEN + f"平民词: {innocent_word} | 卧底词: {undercover_word}")
        print(Fore.GREEN + f"卧底是: Player {u_indices}")
        print(Fore.GREEN + f"=================================")

        for p in self.players:
            if p.id in u_indices:
                p.set_role("undercover", undercover_word)
            else:
                p.set_role("civilian", innocent_word)

    def get_alive_ids(self):
        return [p.id for p in self.players if p.is_alive]

    def check_winner(self):
        alive_ids = self.get_alive_ids()
        undercovers = [i for i in alive_ids if self.players[i].role == "undercover"]
        civilians = [i for i in alive_ids if self.players[i].role == "civilian"]

        if not undercovers:
            print(Fore.CYAN + "\n🎉 游戏结束！平民胜利！(卧底全灭)")
            return True
        if len(undercovers) >= len(civilians):
            print(Fore.MAGENTA + "\n😈 游戏结束！卧底胜利！(卧底人数 >= 平民人数)")
            return True
        return False

    def run(self):
        self.kickoff()
        
        for round_num in range(1, GameConfig.MAX_ROUNDS + 1):
            print(Fore.WHITE + Style.BRIGHT + f"\n\n=========== 第 {round_num} 轮 ===========\n")
            
            # 1. 发言阶段 (Statement Phase)
            current_statements = []
            alive_ids = self.get_alive_ids()
            random.shuffle(alive_ids) # 随机发言顺序

            for pid in alive_ids:
                player = self.players[pid]
                print(Fore.YELLOW + f"Player {pid} 正在思考...", end="\r")
                
                # 传入之前的发言记录
                history_text = "\n".join(current_statements)
                statement = player.speak(history_text)
                
                # 记录并显示
                log = f"Player {pid}: {statement}"
                current_statements.append(log)
                self.round_history.append(log)
                
                color = Fore.RED if player.role == "undercover" else Fore.BLUE
                role_label = "(卧底)" if player.role == "undercover" else "(平民)"
                # 为了演示效果，我把身份显示出来了，实际上在游戏里不应该显示
                print(f"{color}Player {pid} {role_label}: {Fore.RESET}{statement}")
                time.sleep(1) 

            # 2. 投票阶段 (Voting Phase)
            print(Fore.WHITE + "\n🗳️  开始投票...\n")
            votes = {pid: 0 for pid in self.get_alive_ids()}
            vote_details = []

            full_round_history = "\n".join(current_statements)
            
            for pid in self.get_alive_ids():
                player = self.players[pid]
                target, reason = player.vote(full_round_history, self.get_alive_ids())
                votes[target] += 1
                print(f"Player {pid} 投给了 Player {target} -> 理由: {reason}")
                time.sleep(0.5)

            # 3. 结算 (Elimination)
            eliminated = max(votes, key=votes.get)
            max_vote_count = votes[eliminated]
            
            # 处理平票（简单逻辑：如果平票，淘汰ID小的那个，或者你可以加一轮PK）
            # 这里为了简单，直接淘汰得票最高的第一个人
            
            print(Fore.RED + f"\n🚫 Player {eliminated} 被淘汰了！(得票: {max_vote_count})")
            self.players[eliminated].is_alive = False
            
            true_role = self.players[eliminated].role
            print(Fore.RED + f"他的真实身份是: {true_role}")

            if self.check_winner():
                break

if __name__ == "__main__":
    game = UndercoverGame()
    game.run()