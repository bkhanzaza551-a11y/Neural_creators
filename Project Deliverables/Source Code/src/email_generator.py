import random

                                                                     
                                                 
                                                                     

MODULES = [
    {
        "subject": "🧠 Inside ApBot's Brain: NLU Pipeline Diagnostic",
        "title": "🧠 Inside ApBot's Brain",
        "subtitle": "NLU Pipeline Diagnostic Update",
        "content": """
            <p>Did you know? ApBot's custom ML engine is running tokenization, lemmatization, and bag-of-words predictions to classify user support requests in under 50ms.</p>
            <div style="background: #F8FAFC; border: 1px solid #E2E8F0; padding: 20px; border-radius: 10px; font-family: monospace; font-size: 0.85rem; margin: 20px 0;">
              <strong>🛠️ NLU LEMMATIZATION PIPELINE:</strong><br>
              "Recommend a laptop" -> ["recommend", "laptop"]<br>
              "Track order APB-123" -> ["track", "order", "id"]<br>
              <strong>⚡ CLASSIFICATION RESULTS:</strong><br>
              Predicted Intent: <em>product_search</em> (Conf: 99.8%)
            </div>
            <p>We train the model on custom intents in the Admin Dashboard to keep accuracy above 99% without using external web services.</p>
        """
    },
    {
        "subject": "🎙️ Multimodal Voice AI Support Enabled",
        "title": "🎙️ Multimodal Voice AI Support",
        "subtitle": "Voice Assistant Tips for ApBot",
        "content": """
            <p>You can speak to ApBot directly on our landing page using the microphone button 🎙️ or the headset support bubble! Here are some key tips for voice search:</p>
            <div style="background: #FFFDF5; border-left: 4px solid #F59E0B; padding: 15px; margin: 20px 0; border-radius: 4px;">
              <strong>🎯 Clear Speech Capture:</strong> Allow browser microphone access when prompted.<br><br>
              <strong>⚡ Instant Speech Synthesis:</strong> ApBot answers you using modern Web Speech Synthesis TTS. If you don't hear voice responses, make sure the 🗣️ Voice button on the chat window header is active.
            </div>
            <p>Try talking to ApBot now to ask: <em>"Where is my package?"</em></p>
        """
    },
    {
        "subject": "💎 ApBot Pro Tip: Finding the Best Laptops",
        "title": "💻 Finding the Perfect Laptop",
        "subtitle": "ApBot's Hardware Matchmaking",
        "content": """
            <p>Choosing a laptop is hard. That's why ApBot uses a priority-scoring algorithm to find your perfect match.</p>
            <p>Just tell ApBot: <strong>"I need a laptop for gaming under $1500"</strong></p>
            <p>ApBot will cross-reference GPU stats, CPU benchmarks, and your budget to instantly present the top 3 options.</p>
        """
    },
    {
        "subject": "💸 Secret Discount Code Unlocked!",
        "title": "🎁 Exclusive AI Discount",
        "subtitle": "A Gift from Your AI Assistant",
        "content": """
            <p>Because you're testing out ApBot, I've generated a special promo code for you!</p>
            <div style="text-align: center; margin: 30px 0;">
                <span style="background: #10B981; color: white; padding: 10px 20px; font-size: 1.5rem; border-radius: 8px; font-family: monospace; letter-spacing: 2px;">SAVE10</span>
            </div>
            <p>Apply this at checkout for 10% off your entire cart. You can also just ask me "Can you give me a discount?" in the chat window!</p>
        """
    },
    {
        "subject": "🛡️ 30-Day Hassle-Free Returns",
        "title": "🛡️ Risk-Free Shopping",
        "subtitle": "Our Return Policy Explained",
        "content": """
            <p>We want you to love your tech. If you don't, returning it is easy.</p>
            <p>You have 30 days to return any item. Just ask ApBot: <strong>"How do I return an item?"</strong> and I will guide you through the automated RMA process.</p>
        """
    },
    {
        "subject": "🚚 Free Express Shipping on All Orders",
        "title": "🚀 Speed Meets Logistics",
        "subtitle": "Next-Day Shipping Architecture",
        "content": """
            <p>Our backend logistics are fully integrated with the ApBot engine.</p>
            <div style="background: #F8FAFC; border: 1px solid #E2E8F0; padding: 20px; border-radius: 10px; margin: 20px 0;">
              <strong>📦 Standard ETA:</strong> 2 Business Days<br>
              <strong>⚡ Express ETA:</strong> Next Day (Free!)
            </div>
            <p>Ask ApBot "When will my order arrive?" anytime for real-time tracking.</p>
        """
    },
    {
        "subject": "🌟 Top Rated Smartwatches",
        "title": "⌚ Time for an Upgrade",
        "subtitle": "Discover our Smartwatch Collection",
        "content": """
            <p>Looking for a smartwatch? ApBot can help you compare battery life, fitness tracking, and OS compatibility.</p>
            <p>Try asking: <strong>"Compare Apple Watch and Galaxy Watch"</strong></p>
        """
    },
    {
        "subject": "🔒 Enterprise-Grade Security",
        "title": "🔒 Safe & Secure",
        "subtitle": "Your Data is Protected",
        "content": """
            <p>At ApBot Store, your privacy is our priority. Our checkout uses military-grade encryption.</p>
            <p>We do not store your credit card information, and our chat logs are completely isolated to your session.</p>
        """
    },
    {
        "subject": "🎧 Wireless Audio Revolution",
        "title": "🎧 Hear the Difference",
        "subtitle": "Noise Cancelling Excellence",
        "content": """
            <p>Block out the noise and tune into pure audio. From AirPods Pro to Sony WH-1000XM5, we have the best audio gear.</p>
            <p>Tell ApBot: <strong>"I want headphones with the best bass"</strong> and see what it recommends!</p>
        """
    },
    {
        "subject": "🤖 How ApBot Understands Roman Urdu",
        "title": "🗣️ Multilingual Capabilities",
        "subtitle": "Roman Urdu NLU Integration",
        "content": """
            <p>ApBot isn't just an English speaker. It understands Roman Urdu seamlessly!</p>
            <div style="background: #F8FAFC; border: 1px solid #E2E8F0; padding: 20px; border-radius: 10px; font-family: monospace; font-size: 0.85rem; margin: 20px 0;">
              <strong>User:</strong> "Sasta laptop dikhao"<br>
              <strong>ApBot Engine:</strong> Detected Urdu intent. Applying budget constraints & translating to query.<br>
              <strong>Result:</strong> Shows laptops under $500.
            </div>
            <p>Try it out! Type "Mujhe sasta phone chahiye" in the chat.</p>
        """
    },
    {
        "subject": "📱 Smartphone Photography Upgrades",
        "title": "📸 Picture Perfect",
        "subtitle": "The Best Camera Phones",
        "content": """
            <p>Capture memories like a pro. ApBot can recommend phones based purely on camera specs and DXOMARK scores.</p>
            <p>Just ask: <strong>"Which phone has the best camera?"</strong></p>
        """
    },
    {
        "subject": "🔋 Battery Life Champions",
        "title": "🔋 Never Run Out of Juice",
        "subtitle": "Phones & Laptops that Last",
        "content": """
            <p>Tired of charging your device twice a day? ApBot has a specialized filter for battery endurance.</p>
            <p>Try asking: <strong>"Recommend a phone with long battery timing"</strong></p>
        """
    },
    {
        "subject": "🕹️ PC Gaming Essentials",
        "title": "🎮 Level Up Your Setup",
        "subtitle": "High-Performance Gaming Gear",
        "content": """
            <p>From RTX graphics cards to mechanical keyboards, find everything you need to dominate.</p>
            <p>ApBot knows exactly which laptops can handle 4K gaming. Ask: <strong>"Show me gaming laptops"</strong></p>
        """
    },
    {
        "subject": "👤 Meet Team Codex Aura Solutions",
        "title": "🧠 Meet the Makers",
        "subtitle": "Team Codex Aura Solutions",
        "content": """
            <p>ApBot was built with ❤️ by Team Codex Aura Solutions.</p>
            <p>We combined modern frontend frameworks with powerful Python backend logic to create the ultimate AI e-commerce experience.</p>
        """
    },
    {
        "subject": "✅ ApBot Account Activated!",
        "title": "🎉 Welcome Aboard",
        "subtitle": "Your AI Shopping Assistant is Ready",
        "content": """
            <p>Your ApBot profile is now active and isolated to your email address.</p>
            <p>Your chat history will be saved locally so ApBot remembers your preferences next time you shop.</p>
        """
    }
]

def generate_dynamic_email(name, module_idx=None):
    """Generates a dynamic HTML email using one of the 15+ templates."""
    if module_idx is None or module_idx >= len(MODULES):
        module_idx = random.randint(0, len(MODULES) - 1)
        
    mod = MODULES[module_idx]
    
    html = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
      <meta charset="UTF-8">
      <meta name="viewport" content="width=device-width, initial-scale=1.0">
      <!-- Standard email reset & fonts -->
      <link rel="preconnect" href="https://fonts.googleapis.com">
      <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;600;800&family=Sora:wght@700&display=swap" rel="stylesheet">
    </head>
    <body style="margin: 0; padding: 40px 20px; background-color: #F1F5F9; font-family: 'Plus Jakarta Sans', Arial, sans-serif; color: #334155; -webkit-font-smoothing: antialiased;">
      
      <!-- Main Container -->
      <table width="100%" cellpadding="0" cellspacing="0" border="0" style="max-width: 640px; margin: 0 auto; background: #FFFFFF; border-radius: 24px; overflow: hidden; box-shadow: 0 20px 40px -10px rgba(15, 23, 42, 0.1);">
        
        <!-- Header Section with Dynamic Gradient -->
        <tr>
          <td style="background: linear-gradient(135deg, #0F172A 0%, #1E1B4B 100%); padding: 50px 40px; text-align: center; border-bottom: 4px solid #3B82F6;">
            <table width="100%" cellpadding="0" cellspacing="0" border="0">
              <tr>
                <td align="center" style="padding-bottom: 20px;">
                  <div style="width: 56px; height: 56px; background: rgba(59, 130, 246, 0.2); border-radius: 16px; border: 1px solid rgba(59, 130, 246, 0.4); display: inline-block; line-height: 56px; font-size: 28px;">
                    🤖
                  </div>
                </td>
              </tr>
              <tr>
                <td>
                  <h1 style="margin: 0; font-family: 'Sora', sans-serif; font-size: 28px; color: #FFFFFF; letter-spacing: -0.5px; line-height: 1.2;">
                    {mod['title']}
                  </h1>
                  <p style="margin: 12px 0 0; color: #94A3B8; font-size: 16px; font-weight: 600; text-transform: uppercase; letter-spacing: 1.5px;">
                    {mod['subtitle']}
                  </p>
                </td>
              </tr>
            </table>
          </td>
        </tr>

        <!-- Content Section -->
        <tr>
          <td style="padding: 40px;">
            <h2 style="margin: 0 0 24px; font-family: 'Sora', sans-serif; font-size: 22px; color: #0F172A;">
              Hi {name},
            </h2>
            
            <div style="font-size: 16px; line-height: 1.8; color: #475569;">
              {mod['content'].replace('<p>', '<p style="margin: 0 0 20px;">')}
            </div>

            <!-- Call to Action -->
            <table width="100%" cellpadding="0" cellspacing="0" border="0" style="margin-top: 40px;">
              <tr>
                <td align="center">
                  <a href="#" style="display: inline-block; background: #3B82F6; color: #FFFFFF; font-weight: 600; text-decoration: none; padding: 16px 36px; border-radius: 50px; font-size: 16px; box-shadow: 0 10px 20px -5px rgba(59, 130, 246, 0.4); text-transform: uppercase; letter-spacing: 1px;">
                    Chat with ApBot
                  </a>
                </td>
              </tr>
            </table>
          </td>
        </tr>

        <!-- Footer Section -->
        <tr>
          <td style="background: #F8FAFC; padding: 30px 40px; text-align: center; border-top: 1px solid #E2E8F0;">
            <p style="margin: 0; font-size: 13px; color: #64748B; font-weight: 600;">
              ApBot Store <span style="color: #CBD5E1;">•</span> AI Shopping Assistant
            </p>
            <p style="margin: 10px 0 0; font-size: 12px; color: #94A3B8; line-height: 1.6;">
              You're receiving this email because you opted into the ApBot testing program.<br>
              Powered by custom NLU pipeline • Built by Codex Aura Solutions
            </p>
          </td>
        </tr>
      </table>

      <!-- Web Version Link -->
      <table width="100%" cellpadding="0" cellspacing="0" border="0" style="max-width: 640px; margin: 20px auto 0;">
        <tr>
          <td align="center">
            <a href="#" style="color: #94A3B8; font-size: 12px; text-decoration: underline;">View in browser</a>
          </td>
        </tr>
      </table>
    </body>
    </html>
    """
    
    return mod['subject'], html
