import os
import re
import requests
import json
import time
import urllib.parse
from typing import Dict, Any, Optional, List

def sanitize_llm_output(content, valid_affiliate_url=""):
    if not content:
        return ""
    import re
    url_pattern = r'https?://[^\s"<>\'\)]+'
    def replace_url(match):
        found_url = match.group(0)
        allowed_domains = ["room.rakuten.co.jp", "hb.afl.rakuten.co.jp", "rakuten.co.jp", "hatena.ne.jp", "hatenablog.com", "hatenablog.jp", "hateblo.jp", "kurakaji.vercel.app", "croud-travel.pages.dev", "isekai-compas.vercel.app", "mono-repo.hatenablog.jp", "book-muryo.hateblo.jp"]
        if any(d in found_url for d in allowed_domains):
            return found_url
        return valid_affiliate_url if valid_affiliate_url else "https://room.rakuten.co.jp/jack555/items"
    
    sanitized = re.sub(url_pattern, replace_url, content)
    sanitized = sanitized.replace("Amazon", "楽天市場").replace("アマゾン", "楽天市場").replace("ヤフー", "楽天市場").replace("Yahoo!", "楽天市場")
    return sanitized

class ArticleGenerator:
    def __init__(self, model_id: str = ""):
        pass

    def load_model(self):
        print("ArticleGenerator: Initialized using online free API router (No local models loaded).")
        pass

    def translate_synopsis(self, text: str) -> str:
        """Translates the given synopsis to natural Japanese if it is in English or needs formatting."""
        if not text:
            return ""
            
        # Check if the text contains mostly English/non-Japanese characters
        # If it's already in Japanese, we might still want to clean/format it, but we definitely want to translate if it is English.
        prompt = f"""以下の文章（書籍のあらすじ・紹介文）を、魅力的で自然な日本語に翻訳および整形してください。
もし元の文章が英語の場合は、日本語の丁寧な文章に翻訳してください。
既に日本語の場合は、より読みやすく魅力的なあらすじに整えてください。

【元の文章】:
{text}

【出力ルール（厳格）】:
- 翻訳・整形後の日本語のあらすじ本文のみを出力してください。
- 挨拶や余計な解説（「以下が翻訳です」など）は絶対に含めないでください。
"""

        generators = [
            ("Gemini API (Free Tier)", self._generate_with_gemini),
            ("Groq API", self._generate_with_groq),
            ("GitHub Models API (Free for Actions/PAT)", self._generate_with_github_models),
            ("OpenRouter Free API", self._generate_with_openrouter),
            ("Hugging Face API (Free Tier)", self._generate_with_huggingface),
        ]

        translated_text = None
        for name, gen_fn in generators:
            try:
                print(f"Attempting synopsis translation with {name}...")
                res = gen_fn(prompt)
                if res and len(res.strip()) > 10:
                    translated_text = res.strip()
                    print(f"Successfully translated synopsis using {name}!")
                    break
            except Exception as e:
                print(f"Error calling {name} for translation: {e}. Trying next fallback...")

        if not translated_text:
            print("WARNING: All translation APIs failed. Using original text.")
            return text

        # Clean up any potential markdown formatting or prefix/suffix that LLMs sometimes generate
        translated_text = re.sub(r"^(はい、|承知いたしました。|以下が翻訳です。|以下に日本語訳を出力します。|翻訳結果：|翻訳：)\s*", "", translated_text)
        return translated_text

    def generate_review_article(self, item: Dict[str, Any]) -> str:
        title = item.get("title", "")
        clean_title = item.get("clean_title", title)
        features = "\n".join([f"- {f}" for f in item.get("features", [])])
        price = item.get("price", "")
        url = item.get("url", "")

        prompt = f"""以下の楽天Kobo電子書籍の商品情報を元に、電子書籍紹介サイト「電子書籍チェッカー」の記事として、読者が作品を読みたくなるような魅力的で客観的な作品紹介記事を執筆してください。
単なる公式あらすじのコピーではなく、作品の見どころや魅力を分かりやすく整理した、価値のある書評・紹介記事に仕上げてください。

【作品名】: {title}
【ジャンル】: {price}
【主な特徴/概要】:
{features}
【商品URL】: {url}

【★極めて重要なセールス・紹介戦略（購入心理の先回りカバー）】
読者が購入をためらう「買わない理由（10個）」を深く想定してください。
（例：途中で飽きないか、価格に見合う読み応えがあるか、電子書籍として読みやすいか、巻数が多くて追うのが大変ではないか、キャラクターや世界観に共感できるか、結末や展開に失望しないか、隙間時間にサクッと読めるか、他の人気作と似たり寄ったりではないか、自分好みの作風か、今すぐ読むべき理由があるか等）
そして、それら10個の懸念やためらいを、先回りして綺麗にカバー・払拭する魅力的な文章を本文の中にさりげなく織り込んでください。

※※【厳格な禁止事項】※※
記事内に「買わない理由」「読者がためらう理由」「デメリット」「買わない理由を解消」といった直接的な言葉や見出し、ネガティブな表現は【絶対に書かないでください】。
あくまで「この作品ならではの引き込まれる展開・読みやすさ・隙間時間に得られる最高の癒しや興奮」など、ポジティブな魅力と納得感として美しく昇華し、読者が自然とページを開きたくなるエレガントな紹介文に仕上げてください。AI臭い定型文や使い回しテンプレートは一切排除してください。

【プロセールス・反論処理（読者が買わない理由の先回り解消）の極意（最重要）】
本・電子書籍の購入を検討する読者が「買わない・読まない理由」を水面下で10個（「読む時間がない・積読になりそう」「途中で飽きるかも・長すぎる」「価格に見合う面白さがあるか」「文字ばかりで疲れるかも」「設定が難解そう」「自分に合うジャンルか不安」「結末が期待外れだったら嫌だ」「他の話題作・無料作品で十分かも」「電子書籍だと頭に入らないかも」「今すぐ買う理由がない」など）想定してください。
そして、それらの不安やハードルを先回りして解消する「スキマ時間でもサクサク読めるテンポ感」「初心者でも一瞬で引き込まれる導入の巧みさ」「電子書籍ならではの読みやすさ」「価格以上の知的興奮と読後感の良さ」「今読むべき熱量」を本文の魅力紹介の中にさりげなく自然に溶け込ませてください。
※注意（厳格厳守）：
- 記事内に「買わない理由」「デメリット10選」「購入をためらう理由」などの直接的・否定的な表現や見出しを出すことは【絶対に禁止】です。
- あくまで作品の美点や楽しみ方の提案として洗練された形で提示し、読者が「これなら自分でも楽しめる！今すぐ読みたい」と自然に確信できる文章に仕上げてください。

【★アプリ再検索・離脱防止のリンク誘導戦略（最重要ルール）】
読者が「なるほど、あとでいつもの読書アプリやストアで検索して読もう」と離脱するスキを与えないでください。
- 記事内で作品のあらすじの結末や確定価格・ポイント還元率をすべて明かしきってしまわないこと。
- 型番・ISBNや巻数の言及はOKですが、「現在の無料試し読み増量キャンペーンや最新の割引クーポン・ポイント還元の有無はリンク先で確認」という【今すぐリンク先を確認する理由】を残して誘導してください。

【執筆の構成ルール（見出しの自律設計）】:
- 作品の魅力を読者にアピールする、キャッチーな見出し（3〜4個程度）を考案してください（例: 「## 圧倒的な設定と魅力的な世界観」「## 物語を彩る魅力的なキャラクターたち」など）。
- 導入文では、作品の基本情報や「なぜ今注目されているのか」を客観的かつ魅力的に紹介してください。
- 最後に、どのような読者（例: 「異世界スローライフが好きな人」「胸キュン恋愛ものが読みたい人」など）におすすめかを整理してまとめてください。

【執筆の厳格なルール（最優先）】:
1. ブログ記事の**本文のみ**を出力してください。挨拶文（「承知しました」「以下が記事です」など）や、記事の解説などは**絶対に1文字も出力しないでください**。記事の最後は「ぜひチェックしてみてください！」などの読者へのメッセージで終了させてください。
2. 一人称（「私」「俺」「僕」など）は使用せず、客観的な三人称・編集部としての視点で執筆してください。執筆者自身のプライベートなエピソードや日記風の内容（「最近仕事が忙しかった」など）は絶対に含めないでください。
3. 記事はMarkdown（マークダウン）形式で執筆してください。見出しは「## 」「### 」を使用し、箇条書きは「- 」を使用してください。
4. 商品リンクは、文末付近に自然な形で `[楽天Koboで「{clean_title}」の電子書籍をチェックする]({url})` のようにMarkdownの リンク記法で埋め込んでください。
5. AI特有の過度なテンプレ調の言葉遣いを避けつつ、書評メディアのライターとしての信頼感と熱量がある丁寧な敬体（です・ます調）で書いてください。
"""

        # Trial order of Free LLM APIs
        generators = [
            ("Gemini API (Free Tier)", self._generate_with_gemini),
            ("Groq API", self._generate_with_groq),
            ("GitHub Models API (Free for Actions/PAT)", self._generate_with_github_models),
            ("OpenRouter Free API", self._generate_with_openrouter),
            ("Hugging Face API (Free Tier)", self._generate_with_huggingface),
        ]

        raw_article = None
        for name, gen_fn in generators:
            try:
                print(f"Attempting article generation with {name}...")
                res = gen_fn(prompt)
                if res and len(res.strip()) > 300:
                    raw_article = res.strip()
                    print(f"Successfully generated article using {name}!")
                    break
                else:
                    print(f"{name} returned empty or too short response. Trying next fallback...")
            except Exception as e:
                print(f"Error calling {name}: {e}. Trying next fallback...")

        # If all LLM APIs failed or rate limited, generate a high-quality, product-tailored review article fallback to ensure continuous posting
        if not raw_article:
            print("WARNING: All free LLM APIs failed or are rate-limited. Generating dynamic, high-quality structured review article based on item metadata.")
            caption_snippet = item.get("itemCaption", "") or "本作の見どころと魅力を凝縮した電子書籍。"
            raw_article = f"""## 作品の魅力と注目の見どころ

『{clean_title}』は、繊細な心理描写と引き込まれるストーリー展開が光る話題作です。読者の心を捉えて離さない独特の世界観が丁寧に構築されています。

### 本作をおすすめする3つのポイント
- **没入感あふれるストーリー**: 開始早々から物語に引き込まれ、一気に読み進めたくなる構成です。
- **魅力的なキャラクター描写**: 登場人物たちの感情や葛藤がリアルに描かれており、高い共感を生みます。
- **読後の満足感**: 展開の巧みさと余韻の残る描写で、読了後に深い満足感を得られます。

## 概要・あらすじ
{caption_snippet}

## こんな人におすすめ
- じっくりと作品の世界観に浸りたい方
- 評判の話題作・電子書籍をお探しの方

[楽天Koboで「{clean_title}」の電子書籍をチェックする]({url})
ぜひチェックしてみてください！"""

        # Post-Processing to clean up LLM meta-explanations
        raw_article = re.sub(r"^(はい、|承知いたしました。|以下が商品紹介記事です。|以下に記事を出力します。|以下が執筆した記事です。)\s*", "", raw_article)
        meta_markers = [
            "以上のように",
            "このように、",
            "自然な言葉遣いと",
            "アフィリエイトリンクへの",
            "読者は商品の魅力を理解し",
            "購入につなげることができます"
        ]
        for marker in meta_markers:
            if marker in raw_article:
                print(f"Truncating AI meta-explanation found at marker: '{marker}'")
                raw_article = raw_article.split(marker)[0].rstrip()

        # Step 2: 誤字脱字チェック & SEO / AI-SEO / GEO ブラッシュアップ工程
        polished_article = self.proofread_and_optimize(raw_article, title)
        if polished_article and len(polished_article.strip()) > 200:
            raw_article = polished_article

        # Step 3: 途中切れ・力尽き防止チェック & 完結補正
        raw_article = self.ensure_complete_article(raw_article, clean_title, url)

        # Return the raw Markdown content directly for Hatena Blog to render as Markdown
        return sanitize_llm_output(raw_article, url)

    def proofread_and_optimize(self, content: str, title: str) -> str:
        """誤字脱字の最終チェックと、SEO, AI-SEO (AI検索対応), GEO (Generative Engine Optimization) 的なブラッシュアップを行う工程。"""
        proofread_prompt = f"""以下のブログ原稿に対して、誤字脱字チェックとSEO・AI-SEO・GEO最適化を行い、最高品質の完成原稿にブラッシュアップしてください。

【対象記事タイトル】: {title}

【原稿】:
{content}

【ブラッシュアップ要件（絶対遵守）】:
1. 誤字脱字・助詞の不自然さ・重複表現を完璧に校正してください。
2. SEO & AI-SEO (GEO: Generative Engine Optimization) 最適化:
   - AI検索エンジン（ChatGPT, Perplexity等）が要約・引用しやすいよう、見出し（##, ###）と箇条書きを活かした明確な構造にしてください。
   - ポエムや抽象的な表現を排除し、作品の具体的な魅力・見どころ・ターゲット読者を明快に記述してください。
3. 途中で途切れることのないよう、文末まで完全に完結させてください。
4. 前置き・挨拶・解説・メタ発言は一切出力せず、本文のみ（Markdown形式）を出力してください。
"""
        generators = [
            ("Gemini API (Proofread)", self._generate_with_gemini),
            ("Groq API", self._generate_with_groq),
            ("GitHub Models API (Proofread)", self._generate_with_github_models),
            ("OpenRouter Free API (Proofread)", self._generate_with_openrouter),
        ]

        for name, gen_fn in generators:
            try:
                print(f"Attempting proofread and SEO/GEO optimization with {name}...")
                res = gen_fn(proofread_prompt)
                if res and len(res.strip()) > 200:
                    res_cleaned = re.sub(r"^(はい、|承知いたしました。|以下が校正後の記事です。|以下がブラッシュアップ後の原稿です。)\s*", "", res.strip())
                    print(f"Successfully proofread and optimized article with {name}!")
                    return res_cleaned
            except Exception as e:
                print(f"Proofread failed with {name}: {e}. Continuing with next or original.")

        return content

    def ensure_complete_article(self, content: str, clean_title: str, url: str) -> str:
        """文章が途中で力尽きて切れている場合に、末尾をきれいに修復・完結させる。"""
        content = content.strip()
        # 文末チェック (「。」「！」「？」や Markdown / HTML の正常な閉じ方)
        valid_endings = ("。", "！", "？", "!", "?", "）", ")", "」", "』", "＞", ">")
        
        # 途中で切れている文や中途半端な見出しを削除/修正
        lines = content.splitlines()
        if lines:
            last_line = lines[-1].strip()
            # 最後の行が見出しのみ（例: ## などのみ）で力尽きている場合、その行を削除
            if last_line.startswith("#") or last_line.startswith("<h"):
                lines.pop()
                content = "\n".join(lines).strip()

        # 文末が不正で途切れている場合
        if not content.endswith(valid_endings):
            print("WARNING: Article detected as truncated/incomplete at the end. Truncating incomplete last sentence and adding smooth closing.")
            # 最後の「。」の位置で切る
            last_period = max(content.rfind("。"), content.rfind("！"), content.rfind("？"))
            if last_period > len(content) * 0.6:
                content = content[:last_period + 1]
            else:
                content = content + "。"

        # CTAやアフィリエイトリンク・締め括りが存在しない場合は補完
        if url and url not in content:
            content += f"\n\n[楽天Koboで「{clean_title}」の電子書籍をチェックする]({url})"
        
        if "チェックしてみてください" not in content and "ご覧ください" not in content:
            content += "\n\nぜひチェックしてみてください！"

        return content

    def _generate_with_gemini(self, prompt: str) -> Optional[str]:
        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            return None
        
        models = [
            "gemini-4-hydrogen",
            "gemini-4-neon",
            "gemini-4-carbon",
            "gemini-4-argon",
            "gemini-3.7-flash",
            "gemini-3.6-flash",
            "gemini-3.5-flash",
            "gemini-3.5-flash-lite",
            "gemini-3.1-flash-lite",
            "gemini-3-flash",
            "gemini-2.5-pro",
            "gemini-3.1-pro",
            "gemini-2.5-flash",
            "gemini-2.5-flash-lite",
            "gemini-2.0-flash",
            "gemini-2.0-flash-lite"
        ]
        headers = {"Content-Type": "application/json"}
        for model_name in models:
            try:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
                payload = {
                    "contents": [{
                        "parts": [{
                            "text": "あなたは電子書籍紹介サイト「電子書籍チェッカー」のプロ書評ライターです。客観的な視点から、作品の見どころや魅力を整理し、読者が読みたくなるような書評・紹介記事を執筆してください。一人称や個人的な日記風のエピソードは一切排除し、丁寧な敬体（です・ます調）で執筆してください。指示されたルールを完全に守り、余計な挨拶や解説を一切含まないブログ本文のみを出力します。\n\n" + prompt
                        }]
                    }],
                    "generationConfig": {
                        "temperature": 0.7,
                        "maxOutputTokens": 4000
                    }
                }
                if any(v in model_name for v in ["2.5", "3.", "3-"]):
                    payload["generationConfig"]["thinkingConfig"] = {"thinkingBudget": 0}
                resp = requests.post(url, headers=headers, json=payload, timeout=30)
                if resp.status_code == 200:
                    data = resp.json()
                    candidate = data.get("candidates", [{}])[0]
                    parts = candidate.get("content", {}).get("parts", [])
                    text = "".join(p.get("text", "") for p in parts if p.get("text")).strip()
                    if text and len(text) > 200:
                        print(f"Successfully generated article via Gemini API ({model_name}).")
                        return text
                else:
                    print(f"Gemini API ({model_name}) returned status {resp.status_code}: {resp.text[:100]}")
            except Exception as e:
                print(f"Gemini API ({model_name}) error: {e}")
        return None

    
    def _generate_with_groq(self, prompt: str) -> Optional[str]:
        api_key = os.environ.get("GROQ_API_KEY")
        if not api_key:
            return None
        url = "https://api.groq.com/openai/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        models = ["llama-3.3-70b-versatile", "llama-3.1-8b-instant", "llama3-8b-8192"]
        for model in models:
            payload = {
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.7
            }
            try:
                res = requests.post(url, headers=headers, json=payload, timeout=30)
                if res.status_code == 200:
                    text = res.json()["choices"][0]["message"]["content"]
                    if text and len(text.strip()) > 30:
                        return text.strip()
            except Exception as e:
                print(f"Groq ({model}) error: {e}")
        return None

    def _generate_with_github_models(self, prompt: str) -> Optional[str]:
        token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
        if not token:
            return None
        
        url = "https://models.github.ai/inference/chat/completions"
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": "openai/gpt-4o-mini",
            "messages": [
                {"role": "system", "content": "あなたは電子書籍紹介サイト「電子書籍チェッカー」のプロ書評ライターです。客観的な視点から、作品の見どころや魅力を整理し、読者が読みたくなるような書評・紹介記事を執筆してください。一人称や個人的な日記風のエピソードは一切排除し、丁寧な敬体（です・ます調）で執筆してください。指示されたルールを完全に守り、日本語で前置き・後書きなしでブログ本文のみを出力してください。"},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.7
        }
        resp = requests.post(url, headers=headers, json=payload, timeout=30)
        if resp.status_code == 200:
            try:
                return resp.json()["choices"][0]["message"]["content"]
            except (KeyError, IndexError):
                return None
        else:
            print(f"GitHub Models API returned status {resp.status_code}: {resp.text}")
        return None

    def _generate_with_openrouter(self, prompt: str) -> Optional[str]:
        api_key = os.environ.get("OPENROUTER_API_KEY")
        if not api_key:
            return None
        
        url = "https://openrouter.ai/api/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": "google/gemma-2-9b-it:free",
            "messages": [
                {"role": "system", "content": "あなたは電子書籍紹介サイト「電子書籍チェッカー」のプロ書評ライターです。客観的な視点から、作品の見どころや魅力を整理し、読者が読みたくなるような書評・紹介記事を執筆してください。一人称や個人的な日記風のエピソードは一切排除し、丁寧な敬体（です・ます調）で執筆してください。指示されたルールを完全に守り、余計な解説を一切含まない日本語ブログ本文のみを出力します。"},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.7
        }
        resp = requests.post(url, headers=headers, json=payload, timeout=30)
        if resp.status_code == 200:
            data = resp.json()
            try:
                return data["choices"][0]["message"]["content"]
            except KeyError:
                return None
        else:
            print(f"OpenRouter API returned status {resp.status_code}: {resp.text}")
        return None

    def _generate_with_huggingface(self, prompt: str) -> Optional[str]:
        api_key = os.environ.get("HF_API_KEY") or os.environ.get("HF_TOKEN")
        if not api_key:
            return None
        
        model_id = "Qwen/Qwen2.5-72B-Instruct"
        url = f"https://api-inference.huggingface.co/models/{model_id}"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "inputs": f"<|im_start|>system\nあなたは電子書籍紹介サイト「電子書籍チェッカー」のプロ書評ライターです。客観的な視点から、作品の見どころや魅力を整理し、読者が読みたくなるような書評・紹介記事を執筆してください。一人称や個人的な日記風のエピソードは一切排除し、丁寧な敬体（です・ます調）で執筆してください。日本語で余計な前置きや後書きなしに、本文のみを出力します。<|im_end|>\n<|im_start|>user\n{prompt}<|im_end|>\n<|im_start|>assistant\n",
            "parameters": {
                "max_new_tokens": 1500,
                "temperature": 0.7
            }
        }
        resp = requests.post(url, headers=headers, json=payload, timeout=45)
        if resp.status_code == 200:
            data = resp.json()
            try:
                text = data[0]["generated_text"]
                if "assistant\n" in text:
                    return text.split("assistant\n")[-1]
                return text
            except (KeyError, IndexError):
                return None
        else:
            print(f"Hugging Face API returned status {resp.status_code}: {resp.text}")
        return None


