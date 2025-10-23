from flask import Flask, request, jsonify
from flask_cors import CORS
import requests
import os
import json
from dotenv import load_dotenv
import random
import re

# Load environment variables
load_dotenv()

app = Flask(__name__)
CORS(app)

# OpenRouter API Configuration
OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")

# Free models available on OpenRouter
FREE_MODELS = [
    "google/gemini-flash-1.5",
    "google/gemini-pro-1.5",
    "meta-llama/llama-3.1-8b-instruct",
    "microsoft/wizardlm-2-8x22b",
]

@app.route("/")
def home():
    return "AI Career Counseling Backend Running!"

def extract_json_from_text(text):
    """
    Try to pull a JSON array from a model response even if it includes commentary.
    Falls back to raising JSONDecodeError if not found.
    """
    # First try to find the first '[' ... matching ']' block
    start = text.find('[')
    end = text.rfind(']')
    if start != -1 and end != -1 and end > start:
        candidate = text[start:end+1]
        # Clean common formatting issues
        candidate = candidate.replace('\\"', '"').replace('\\n', ' ')
        return candidate
    return text  # let json.loads raise if not valid

@app.route("/api/generate-questions", methods=["POST"])
def generate_questions():
    try:
        data = request.json or {}
        skill = data.get("skill", "").strip() or "General Skill"
        number = 10  # Force 10 always
        question_types = data.get("questionTypes", ["multiple_choice", "scenario_based", "behavioral", "technical", "practical"])

        print(f"🎯 Generating {number} questions for skill: {skill}")

        # Enhanced skill-specific keywords
        skill_keywords = {
            "Programming": ["algorithms", "data structures", "OOP", "debugging", "performance", "code review", "version control", "testing"],
            "Data Analysis": ["pandas", "data cleaning", "visualization", "statistics", "insights", "SQL", "machine learning", "EDA"],
            "Cloud Computing": ["AWS", "GCP", "Azure", "deployment", "scaling", "infrastructure", "containers", "serverless"],
            "Web Development": ["HTML", "CSS", "JavaScript", "frontend", "backend", "APIs", "frameworks", "responsive design"],
            "Communication": ["feedback", "presentation", "active listening", "clarity", "negotiation", "public speaking", "writing"],
            "Leadership": ["team management", "decision making", "strategic planning", "mentoring", "conflict resolution", "vision"],
            "Problem Solving": ["analytical thinking", "root cause analysis", "creativity", "logical reasoning", "troubleshooting"],
            "Project Management": ["agile", "scrum", "budgeting", "timeline", "stakeholders", "risk management", "delivery"],
            "Cybersecurity": ["encryption", "firewalls", "vulnerability", "penetration testing", "compliance", "incident response"],
            "AI/ML": ["neural networks", "training models", "data preprocessing", "inference", "ethical AI", "model deployment"]
        }
        
        # Get keywords for the skill or use generic ones
        keywords = skill_keywords.get(skill, [])
        if not keywords:
            # Generate relevant keywords based on skill name
            keywords = [skill.lower(), "fundamentals", "advanced concepts", "best practices"]
            if " " in skill:
                keywords.extend(skill.lower().split())

        # Few-shot examples - helps model produce diverse, on-topic questions
        few_shot_examples = [
            {
                "id": 1,
                "question": f"In {skill}, how would you optimize a slow-running process that uses {keywords[0] if keywords else 'key concepts'}?",
                "type": "scenario_based",
                "options": [
                    "I would follow standard steps and ask for help from experienced colleagues",
                    "I would profile the process and make incremental optimizations based on findings",
                    "I would redesign the critical path and refactor for better performance",
                    "I would architect a new solution and measure improvements with comprehensive benchmarks"
                ]
            },
            {
                "id": 2,
                "question": f"Which statement best describes your familiarity with {keywords[1] if len(keywords) > 1 else 'advanced techniques'} in {skill}?",
                "type": "multiple_choice",
                "options": [
                    "Heard of it but haven't used it in practice",
                    "Used at a basic level in small projects or exercises",
                    "Used it regularly in professional work and can debug related issues",
                    "Mentor others on this topic and establish best practices for the team"
                ]
            }
        ]

        prompt_system = """You are a helpful assessment designer. Produce EXACTLY 10 JSON question objects about the given skill.

CRITICAL REQUIREMENTS:
- Return ONLY a JSON array, no other text
- Each question must have: id, question, type, and exactly 4 options
- Options should progress from beginner to expert level
- Make questions diverse and relevant to the specific skill
- Include different question types: multiple_choice, scenario_based, behavioral, technical, practical

FORMAT:
[
  {
    "id": 1,
    "question": "clear question text",
    "type": "question_type",
    "options": ["beginner", "intermediate", "advanced", "expert"]
  }
]"""

        # Build user message with skill context
        user_content = f"""Skill: {skill}
Keywords: {', '.join(keywords[:5])}
Required: 10 questions mixing these types: {', '.join(question_types)}

Generate exactly 10 questions that:
- Are specific to {skill} and use the provided keywords
- Have 4 progressive options showing skill levels
- Cover different aspects of the skill
- Are practical and relevant to real-world applications

Examples of good format (do not copy these exact questions):
{json.dumps(few_shot_examples, indent=2)}"""

        headers = {
            "Authorization": f"Bearer {OPENROUTER_API_KEY}",
            "Content-Type": "application/json",
        }

        payload = {
            "model": "google/gemini-flash-1.5",
            "messages": [
                {"role": "system", "content": prompt_system},
                {"role": "user", "content": user_content}
            ],
            "temperature": 0.8,   # Slightly higher for more diversity
            "max_tokens": 3000,   # Increased for 10 questions
            "top_p": 0.9,
        }

        if not OPENROUTER_API_KEY:
            questions = generate_dynamic_fallback_questions(skill, number)
            print(f"🔄 Using fallback (no API key): {len(questions)} questions")
            return jsonify({"questions": questions})

        response = requests.post(OPENROUTER_API_URL, headers=headers, json=payload, timeout=45)

        if response.status_code == 200:
            result = response.json()
            text = result["choices"][0]["message"]["content"]
            print(f"✅ API returned response for {skill}")

            try:
                json_text = extract_json_from_text(text)
                questions = json.loads(json_text)
                
                # Validate and clean the questions
                valid_questions = []
                unique_texts = set()
                
                for q in questions:
                    if not isinstance(q, dict):
                        continue
                        
                    q_text = (q.get("question") or "").strip()
                    if not q_text or len(q_text) < 10:
                        continue
                        
                    # Check for duplicates
                    if q_text.lower() in unique_texts:
                        continue
                    unique_texts.add(q_text.lower())
                    
                    # Ensure options exist and have 4 items
                    opts = q.get("options") or []
                    if len(opts) != 4:
                        # Try to fix options if possible
                        if len(opts) > 4:
                            opts = opts[:4]
                        else:
                            continue
                    
                    # Ensure proper structure
                    valid_q = {
                        "id": q.get("id", len(valid_questions) + 1),
                        "question": q_text,
                        "type": q.get("type", "multiple_choice"),
                        "options": opts
                    }
                    valid_questions.append(valid_q)

                print(f"📊 Validated {len(valid_questions)} questions from AI")
                
                # Ensure we have exactly 10 questions
                if len(valid_questions) > number:
                    valid_questions = valid_questions[:number]
                elif len(valid_questions) < number:
                    needed = number - len(valid_questions)
                    print(f"🔄 Generating {needed} fallback questions to reach 10")
                    additional = generate_dynamic_fallback_questions(skill, needed, start_id=len(valid_questions)+1)
                    valid_questions.extend(additional)

                print(f"🎉 Final: {len(valid_questions)} questions for {skill}")
                return jsonify({"questions": valid_questions})

            except Exception as e:
                print(f"❌ Error parsing AI output: {e}")
                print(f"📄 Raw response: {text[:500]}...")
                questions = generate_dynamic_fallback_questions(skill, number)
                return jsonify({"questions": questions})

        else:
            print(f"❌ OpenRouter call failed: {response.status_code}")
            questions = generate_dynamic_fallback_questions(skill, number)
            return jsonify({"questions": questions})

    except Exception as exc:
        print(f"💥 Exception in generate_questions: {exc}")
        questions = generate_dynamic_fallback_questions(skill or "General", 10)
        return jsonify({"questions": questions})

def generate_dynamic_fallback_questions(skill, number, start_id=1):
    """Generate diverse fallback questions with better skill relevance"""
    
    skill = skill or "General"
    
    # Enhanced keyword system
    base_keywords = {
        "Programming": ["algorithms", "runtime optimization", "debugging", "OOP", "code quality", "version control", "testing"],
        "Data Analysis": ["pandas", "data visualization", "EDA", "statistics", "SQL queries", "data cleaning", "insights"],
        "Cloud Computing": ["deployment", "containers", "auto-scaling", "infrastructure", "serverless", "monitoring"],
        "Web Development": ["JavaScript", "frontend frameworks", "REST APIs", "responsive design", "performance", "accessibility"],
        "Communication": ["active listening", "presentation skills", "written communication", "feedback", "negotiation"],
        "Leadership": ["team management", "strategic planning", "decision making", "mentoring", "stakeholder management"],
        "Problem Solving": ["analytical thinking", "root cause analysis", "creative solutions", "logical reasoning"],
        "Project Management": ["agile methodology", "budget management", "timeline planning", "risk assessment", "stakeholders"],
        "Cybersecurity": ["encryption", "firewall configuration", "vulnerability assessment", "incident response"],
        "AI/ML": ["neural networks", "model training", "data preprocessing", "ethical considerations", "deployment"]
    }
    
    keywords = base_keywords.get(skill, [])
    if not keywords:
        # Create relevant keywords from skill name
        base_terms = ["fundamentals", "advanced techniques", "best practices", "tools", "methodologies"]
        keywords = [skill.lower()] + base_terms
        if " " in skill:
            keywords.extend(skill.lower().split())

    # Enhanced question templates with more variety
    templates = [
        # Multiple Choice Templates
        ("multiple_choice", [
            "How would you rate your practical experience with {kw} in {skill}?",
            "Which description best matches your skill level with {kw} when applied to {skill}?",
            "How comfortable are you implementing solutions that involve {kw} in {skill} contexts?",
            "What's your depth of understanding regarding {kw} principles in {skill}?"
        ]),
        
        # Scenario-based Templates
        ("scenario_based", [
            "You're facing a critical production issue in {skill} related to {kw}. What's your approach?",
            "How would you handle a situation where {kw} implementation in {skill} isn't meeting performance expectations?",
            "Describe your response to a complex {skill} challenge that requires expertise in {kw}.",
            "A team member is struggling with {kw} concepts in {skill}. How do you assist them?"
        ]),
        
        # Behavioral Templates
        ("behavioral", [
            "How do you approach learning new advancements in {kw} for {skill} improvement?",
            "Describe your method for staying updated with evolving {kw} practices in {skill}.",
            "How do you handle conflicting opinions about {kw} implementation in {skill} projects?",
            "What's your strategy for mentoring others on {kw} applications in {skill}?"
        ]),
        
        # Technical Templates
        ("technical", [
            "Which tools or technologies have you used for {kw} in {skill} environments?",
            "How would you architect a solution that optimally uses {kw} for {skill} requirements?",
            "What's your experience with configuring and optimizing {kw} for {skill} applications?",
            "Describe your approach to troubleshooting {kw}-related issues in {skill} systems."
        ]),
        
        # Practical Templates
        ("practical", [
            "Walk through how you'd implement a real-world {skill} solution using {kw}.",
            "Describe a project where you successfully applied {kw} to solve a {skill} challenge.",
            "What steps would you take to build a proof-of-concept demonstrating {kw} in {skill}?",
            "How do you validate that {kw} implementations meet {skill} requirements and standards?"
        ])
    ]

    # Progressive option templates
    def create_progressive_options(keyword, skill_name):
        base_options = [
            [
                f"Basic awareness of {keyword} concepts",
                f"Practical experience with {keyword} in small projects",
                f"Advanced application of {keyword} in complex scenarios",
                f"Expert-level mastery and innovation with {keyword}"
            ],
            [
                f"Limited exposure to {keyword} in {skill_name}",
                f"Comfortable using {keyword} for standard {skill_name} tasks",
                f"Proficient in optimizing {keyword} for {skill_name}",
                f"Leading {keyword} implementation and strategy for {skill_name}"
            ],
            [
                f"Follow tutorials and guides for {keyword}",
                f"Apply {keyword} independently in typical situations",
                f"Design sophisticated solutions using {keyword}",
                f"Pioneer new approaches with {keyword} in {skill_name}"
            ]
        ]
        return random.choice(base_options)

    questions = []
    used_questions = set()

    for i in range(number):
        attempts = 0
        while attempts < 5:  # Try to generate unique question
            qtype, qtemplates = random.choice(templates)
            template = random.choice(qtemplates)
            kw = random.choice(keywords)
            
            qtext = template.format(skill=skill, kw=kw)
            
            if qtext.lower() not in used_questions:
                used_questions.add(qtext.lower())
                opts = create_progressive_options(kw, skill)
                
                questions.append({
                    "id": start_id + i,
                    "question": qtext,
                    "type": qtype,
                    "options": opts
                })
                break
            attempts += 1
        else:
            # If we can't generate unique, use a fallback template
            qtext = f"What is your experience level with {skill} fundamentals and advanced concepts?"
            opts = create_progressive_options(skill, skill)
            questions.append({
                "id": start_id + i,
                "question": qtext,
                "type": "multiple_choice",
                "options": opts
            })

    # Ensure we have exactly the requested number
    return questions[:number]

@app.route("/api/analyze-skills", methods=["POST"])
def analyze_skills():
    try:
        data = request.json or {}
        skill = data.get("skill", "").strip()
        user_answers = data.get("userAnswers", {})
        questions = data.get("questions", [])
        
        print(f"📊 Analyzing {skill} with {len(user_answers)} answers")

        if not skill or not user_answers:
            return jsonify({
                "error": "Missing required data: skill and userAnswers are required"
            }), 400

        # If no API key, use fallback analysis
        if not OPENROUTER_API_KEY:
            analysis_data = generate_comprehensive_skill_analysis(skill, user_answers, questions)
            return jsonify(analysis_data)

        # Prepare the analysis prompt with user answers
        answer_analysis = []
        for q_id, answer_data in user_answers.items():
            # Find the corresponding question
            question_obj = next((q for q in questions if str(q.get('id')) == str(q_id)), {})
            question_text = question_obj.get('question', 'Unknown question')
            user_answer = answer_data.get('answer', 'No answer provided')
            question_type = question_obj.get('type', 'multiple_choice')
            
            answer_analysis.append(f"Q: {question_text}")
            answer_analysis.append(f"A: {user_answer}")
            answer_analysis.append(f"Type: {question_type}")
            answer_analysis.append("---")

        analysis_prompt = f"""
Skill Being Assessed: {skill}
Total Questions: {len(questions)}
Questions Answered: {len(user_answers)}

QUESTION AND ANSWER ANALYSIS:
{chr(10).join(answer_analysis)}

Please analyze the user's skill level in {skill} based on their answers above.

CRITICAL REQUIREMENTS:
1. Calculate an overall score out of 10 based on answer quality and depth
2. Provide detailed analysis of strengths and weaknesses
3. Give specific, actionable improvement suggestions
4. Include learning resources and practice recommendations
5. Consider the variety of question types answered

RESPONSE FORMAT (JSON ONLY):
{{
    "score": 7.5,
    "level": "Intermediate",
    "analysis": "Detailed analysis text with sections and emojis...",
    "strengths": ["strength1", "strength2", "strength3"],
    "weaknesses": ["weakness1", "weakness2"],
    "improvements": ["improvement1", "improvement2", "improvement3"],
    "resources": ["resource1", "resource2"],
    "action_plan": {{
        "immediate": ["step1", "step2"],
        "short_term": ["step1", "step2"],
        "long_term": ["goal1", "goal2"]
    }}
}}

IMPORTANT:
- Use emojis in analysis for better readability (🎯📊💡🚀)
- Be encouraging and constructive
- Make recommendations specific to {skill}
- Score should reflect actual proficiency (1-10 scale)
- Return ONLY JSON, no other text
"""

        headers = {
            "Authorization": f"Bearer {OPENROUTER_API_KEY}",
            "Content-Type": "application/json",
        }

        payload = {
            "model": "google/gemini-flash-1.5",
            "messages": [
                {
                    "role": "system",
                    "content": "You are an expert skills assessor. Analyze user answers and provide comprehensive skill evaluation in JSON format only."
                },
                {
                    "role": "user",
                    "content": analysis_prompt
                }
            ],
            "temperature": 0.7,
            "max_tokens": 2000,
        }

        response = requests.post(OPENROUTER_API_URL, headers=headers, json=payload, timeout=30)

        if response.status_code == 200:
            result = response.json()
            analysis_text = result["choices"][0]["message"]["content"]
            
            print(f"✅ AI Analysis received for {skill}")
            
            try:
                # Try to extract JSON from response
                start = analysis_text.find('{')
                end = analysis_text.rfind('}') + 1
                if start != -1 and end != -1:
                    json_text = analysis_text[start:end]
                    analysis_data = json.loads(json_text)
                else:
                    analysis_data = json.loads(analysis_text)
                
                # Validate required fields
                if 'score' not in analysis_data:
                    analysis_data['score'] = calculate_fallback_score(user_answers)
                if 'level' not in analysis_data:
                    analysis_data['level'] = get_level_from_score(analysis_data['score'])
                if 'analysis' not in analysis_data:
                    analysis_data['analysis'] = generate_fallback_analysis(skill, analysis_data.get('score', 5.0))
                
                return jsonify(analysis_data)
                
            except json.JSONDecodeError as e:
                print(f"❌ JSON parse error in analysis: {e}")
                print(f"📄 Raw analysis response: {analysis_text[:500]}...")
                # Fallback to generated analysis
                analysis_data = generate_comprehensive_skill_analysis(skill, user_answers, questions)
                return jsonify(analysis_data)
                
        else:
            print(f"❌ Analysis API call failed: {response.status_code}")
            analysis_data = generate_comprehensive_skill_analysis(skill, user_answers, questions)
            return jsonify(analysis_data)

    except Exception as e:
        print(f"💥 Exception in analyze_skills: {str(e)}")
        analysis_data = generate_comprehensive_skill_analysis(skill, user_answers, questions)
        return jsonify(analysis_data)

def calculate_fallback_score(user_answers):
    """Calculate a fallback score based on answer patterns"""
    if not user_answers:
        return 5.0
    
    score_sum = 0
    for answer_data in user_answers.values():
        answer = str(answer_data.get('answer', '')).lower()
        
        # Score based on answer content (simple heuristic)
        if any(word in answer for word in ['expert', 'master', 'innovate', 'architect', 'lead', 'establish']):
            score_sum += 4
        elif any(word in answer for word in ['advanced', 'complex', 'optimize', 'mentor', 'systematically']):
            score_sum += 3
        elif any(word in answer for word in ['solid', 'proficient', 'independent', 'standard']):
            score_sum += 2
        elif any(word in answer for word in ['basic', 'fundamental', 'guidance', 'tutorial']):
            score_sum += 1
        else:
            score_sum += 0.5
    
    average_score = (score_sum / len(user_answers) / 4) * 10
    return min(10.0, max(1.0, round(average_score, 1)))

def get_level_from_score(score):
    """Convert score to skill level"""
    score_val = float(score)
    if score_val >= 9: return "Expert"
    elif score_val >= 7: return "Advanced"
    elif score_val >= 5: return "Intermediate"
    elif score_val >= 3: return "Beginner"
    else: return "Novice"

def generate_fallback_analysis(skill, score):
    """Generate fallback analysis text"""
    level = get_level_from_score(score)
    
    return f"""
🎯 SKILL ASSESSMENT: {skill.upper()}

📊 OVERALL SCORE: {score}/10
🏆 SKILL LEVEL: {level}

Based on your assessment responses, here's your skill evaluation:

✅ STRENGTHS IDENTIFIED:
• Solid foundational knowledge in {skill}
• Good understanding of core concepts
• Willingness to learn and improve

🔍 AREAS FOR IMPROVEMENT:
• Need more practical application experience
• Could benefit from advanced techniques
• Consider real-world project implementation

💡 RECOMMENDATIONS:

IMMEDIATE ACTIONS (Next 30 days):
• Practice daily with {skill} exercises
• Complete online tutorials and courses
• Join {skill} communities for support

SHORT-TERM GOALS (1-3 months):
• Build small projects using {skill}
• Participate in coding challenges
• Network with {skill} professionals

LONG-TERM STRATEGY (3-6 months):
• Contribute to open-source projects
• Pursue advanced certifications
• Mentor others in {skill}

🚀 SUCCESS TIPS:
• Set specific, measurable goals
• Practice consistently
• Seek feedback regularly
• Stay updated with industry trends
"""

def generate_comprehensive_skill_analysis(skill, user_answers, questions):
    """Generate comprehensive fallback analysis"""
    score = calculate_fallback_score(user_answers)
    level = get_level_from_score(score)
    
    # Determine strengths and improvements based on score
    if score >= 8:
        strengths = [
            "Strong theoretical foundation",
            "Good practical application skills", 
            "Effective problem-solving approach",
            "Clear understanding of advanced concepts"
        ]
        improvements = [
            "Explore specialized areas within the field",
            "Contribute to community knowledge",
            "Mentor others and share expertise",
            "Stay updated with cutting-edge developments"
        ]
    elif score >= 6:
        strengths = [
            "Solid foundational knowledge",
            "Good learning capability",
            "Practical application skills",
            "Understanding of core principles"
        ]
        improvements = [
            "Gain more hands-on experience",
            "Work on complex projects",
            "Learn advanced methodologies", 
            "Improve depth of technical knowledge"
        ]
    else:
        strengths = [
            "Basic understanding of concepts",
            "Willingness to learn and improve",
            "Foundation for growth",
            "Awareness of key areas"
        ]
        improvements = [
            "Focus on fundamentals and core concepts",
            "Practice regularly with exercises",
            "Follow structured learning path",
            "Build small projects for experience"
        ]
    
    return {
        "score": score,
        "level": level,
        "analysis": generate_fallback_analysis(skill, score),
        "strengths": strengths,
        "weaknesses": [f"Need more {skill} project experience", f"Limited exposure to advanced {skill} scenarios"],
        "improvements": improvements,
        "resources": [
            f"Online courses for {skill}",
            f"Practice platforms for {skill}",
            f"Community forums for {skill}",
            f"Official {skill} documentation"
        ],
        "action_plan": {
            "immediate": [
                "Complete basic tutorials and exercises",
                "Join relevant online communities",
                "Set up development environment"
            ],
            "short_term": [
                "Build small practice projects",
                "Participate in skill challenges",
                "Network with professionals"
            ],
            "long_term": [
                "Work on complex real-world projects",
                "Pursue advanced certifications", 
                "Contribute to open-source projects"
            ]
        }
    }

if __name__ == "__main__":
    print("🎯 AI Skills Assessment Backend Started!")
    print("📍 Server running at: http://localhost:5000")
    print("🔑 API Key configured:", "Yes" if OPENROUTER_API_KEY else "No")
    print("📝 Question count: 10 questions per assessment")
    
    if not OPENROUTER_API_KEY:
        print("❌ Please get FREE API key from: https://openrouter.ai/")
        print("   Then add to .env file as: OPENROUTER_API_KEY=your_key_here")
    
    app.run(debug=True, port=5000)