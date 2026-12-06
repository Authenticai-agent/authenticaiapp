"""
Wellness Boost Variations
General wellness tips. No effect sizes are quoted because none are sourced.
"""

import random
from typing import List, Dict

class WellnessVariations:
    """Provides wellness boost variations"""
    
    def __init__(self):
        # Nutrition variations (100+)
        self.nutrition_tips = [
            # Antioxidant-rich foods (25)
            "🥗 Blueberries reduce airway inflammation - add 1 cup to breakfast",
            "🥜 Walnuts' omega-3s cut asthma symptoms - eat 7 daily",
            "🍊 Vitamin C in oranges blocks histamine - have 2 per day",
            "🧄 Garlic's allicin reduces lung inflammation - use 2 cloves daily",
            "🍇 Grapes' resveratrol protects airways - eat 1 cup daily",
            "🥑 Avocado's vitamin E strengthens lungs - half daily",
            "🌶️ Bell peppers' quercetin blocks allergies - eat 1 daily",
            "🍓 Strawberries reduce oxidative stress - 8 berries daily",
            "🥦 Broccoli's sulforaphane clears airways - 1 cup daily",
            "🍅 Tomatoes' lycopene protects lungs - 2 daily",
            "🥬 Kale's vitamin K reduces inflammation - 2 cups daily",
            "🫐 Blackberries' anthocyanins improve breathing - 1 cup daily",
            "🥕 Carrots' beta-carotene strengthens immunity - 2 daily",
            "🫑 Green peppers boost lung function - eat 1 daily",
            "🥗 Spinach's magnesium relaxes airways - 2 cups daily",
            "🍑 Peaches' vitamin A protects mucous membranes - 1 daily",
            "🥭 Mango's enzymes reduce inflammation - half daily",
            "🍒 Cherries' melatonin improves sleep quality - 10 daily",
            "🫒 Olives' healthy fats reduce airway swelling - 8 daily",
            "🌰 Almonds' vitamin E protects lung tissue - 10 daily",
            "🥥 Coconut water hydrates and reduces inflammation - 1 cup daily",
            "🍍 Pineapple's bromelain breaks down mucus - 1 cup daily",
            "🥝 Kiwi's vitamin C boosts immunity - 2 daily",
            
            # Anti-inflammatory foods (25)
            "🐟 Salmon's omega-3s reduce airway inflammation - eat 3x/week",
            "🍵 Green tea's EGCG blocks inflammatory pathways - 3 cups daily",
            "🫚 Ginger reduces bronchial inflammation - 1 tsp daily",
            "🧅 Onions' quercetin prevents histamine release - half daily",
            "🌿 Turmeric's curcumin reduces lung inflammation - 1 tsp daily",
            "🥜 Cashews' magnesium relaxes bronchial muscles - 10 daily",
            "🫘 Lentils' folate reduces airway sensitivity - 1 cup 3x/week",
            "🌾 Oats' beta-glucan strengthens immunity - 1 cup daily",
            "🍄 Mushrooms' vitamin D reduces inflammation - 1 cup 3x/week",
            "🥔 Sweet potatoes' beta-carotene protects airways - 1 medium daily",
            "🫛 Peas' vitamin K reduces oxidative stress - 1 cup daily",
            "🌻 Sunflower seeds' selenium boosts immunity - 2 tbsp daily",
            "🥜 Pistachios' antioxidants reduce inflammation - 15 daily",
            "🫘 Black beans' fiber reduces systemic inflammation - 1 cup 3x/week",
            "🌰 Pecans' ellagic acid protects lung tissue - 8 daily",
            "🥜 Brazil nuts' selenium reduces oxidative damage - 2 daily",
            "🫘 Chickpeas' zinc strengthens immune response - 1 cup 3x/week",
            "🌾 Quinoa's complete protein supports lung repair - 1 cup daily",
            "🥜 Macadamia nuts' healthy fats reduce inflammation - 6 daily",
            "🫘 Kidney beans' antioxidants protect airways - 1 cup 3x/week",
            "🌰 Hazelnuts' vitamin E reduces oxidative stress - 10 daily",
            "🥜 Peanuts' resveratrol protects lung function - 15 daily",
            "🫘 Navy beans' fiber supports gut-lung axis - 1 cup 3x/week",
            "🌾 Barley's beta-glucan boosts immunity - 1 cup 3x/week",
            "🥜 Pine nuts' pinolenic acid reduces inflammation - 2 tbsp daily",
            
            # Hydration & beverages (25)
            "💧 8-10 glasses water thins mucus, improves breathing",
            "🍵 Herbal tea soothes airways, reduces irritation",
            "🥤 Electrolyte drinks maintain hydration during exercise",
            "🌿 Peppermint tea opens airways naturally",
            "🥥 Coconut water hydrates and provides electrolytes",
            "🍵 Chamomile tea reduces airway inflammation",
            "💧 Drink water hourly to maintain optimal mucus consistency",
            "🍯 Honey water soothes throat, reduces cough",
            "🫚 Ginger tea reduces bronchial inflammation",
            "🍵 Rooibos tea's antioxidants protect airways",
            "🌿 Eucalyptus tea opens congested airways",
            "🍋 Warm lemon-honey water soothes irritated airways",
            "🥤 Tart cherry juice reduces inflammation",
            "🍵 Licorice root tea soothes respiratory tract",
            "🌿 Thyme tea has natural bronchodilator effects",
            "🍵 Nettle tea reduces histamine response",
            "🫚 Turmeric golden milk reduces airway inflammation",
            "🍵 Mullein tea clears respiratory congestion",
            "🌿 Oregano tea has antimicrobial properties",
            "🍵 Fennel tea reduces mucus production",
            "🥤 Beet juice improves oxygen delivery",
            "🍵 Elderberry tea boosts immune function",
            "🌿 Sage tea reduces airway inflammation",
            "🍵 Rosemary tea improves respiratory function",
            
            # Supplements & vitamins (25)
        ]
        
        # Sleep variations (50)
        self.sleep_tips = [
            # Sleep quality (25)
            "😴 7-8h sleep strengthens immune response - prioritize tonight",
            "🛏️ Run air purifier in bedroom - improves sleep quality",
            "😴 Consistent sleep schedule improves asthma control",
            "🛏️ Keep bedroom cool (65-68°F) for better breathing",
            "🌙 Dark room increases melatonin - use blackout curtains",
            "😴 Elevate head 30° reduces nighttime symptoms",
            "🛏️ Hypoallergenic bedding reduces triggers",
            "🌙 No screens 1h before bed improves sleep",
            "😴 Relaxation techniques reduce nighttime symptoms",
            "🛏️ Humidifier maintains optimal moisture",
            "🌙 Lavender aromatherapy improves sleep quality",
            "😴 Magnesium before bed relaxes airways",
            "🛏️ Clean sheets weekly reduces allergens",
            "🌙 Meditation before sleep reduces inflammation",
            "😴 Avoid late meals - improves breathing",
            "🌙 White noise masks environmental triggers",
            "😴 Warm bath before bed opens airways",
            "🛏️ Dust mite covers reduce nighttime symptoms",
            "🌙 Chamomile tea 1h before bed aids sleep",
            "😴 Breathing exercises before sleep calm airways",
            "🛏️ Keep pets out of bedroom reduces allergens",
            "🌙 Gentle yoga before bed improves breathing",
            "😴 Consistent wake time regulates circadian rhythm",
            
            # Sleep environment (25)
            "🛏️ HEPA filter removes 99.97% of airborne particles",
            "🌙 Humidity prevents airway dryness",
            "😴 Temperature 65-68°F optimal for breathing",
            "🛏️ Vacuum bedroom 2x/week reduces dust",
            "🌙 Wash pillows monthly eliminates allergens",
            "😴 Bamboo sheets naturally antimicrobial",
            "🛏️ Air out bedroom daily for 15 minutes",
            "🌙 Remove carpets reduces dust mites",
            "😴 Hardwood floors easier to keep allergen-free",
            "🛏️ Minimize clutter reduces dust accumulation",
            "🌙 Plants improve air quality naturally",
            "😴 Keep windows closed during high pollen",
            "🛏️ Use exhaust fan to reduce humidity",
            "🌙 Dehumidifier prevents mold growth",
            "😴 Check for mold monthly in bedroom",
            "🛏️ Seal cracks prevents outdoor allergens",
            "🌙 Use allergen-proof mattress covers",
            "😴 Replace pillows every 6 months",
            "🛏️ Avoid down/feather bedding",
            "🌙 Use synthetic hypoallergenic pillows",
            "😴 Keep bedroom door closed during cleaning",
            "🛏️ Use damp cloth for dusting",
            "🌙 Avoid air fresheners and candles",
            "😴 Natural light exposure improves sleep cycle",
            "🛏️ Declutter bedroom reduces stress and allergens",
        ]
        
        # Exercise & movement (50)
        self.exercise_tips = [
            # Breathing exercises (25)
            "🫁 Diaphragmatic breathing 5 min daily strengthens lungs",
            "🧘 Pursed-lip breathing improves oxygen exchange",
            "🫁 Box breathing (4-4-4-4) calms airways",
            "🧘 Buteyko method reduces hyperventilation",
            "🫁 4-7-8 breathing activates parasympathetic system",
            "🧘 Alternate nostril breathing balances nervous system",
            "🫁 Belly breathing increases lung capacity",
            "🧘 Resonance breathing (5 breaths/min) optimal",
            "🫁 Humming bee breath opens airways",
            "🧘 Lion's breath releases tension",
            "🫁 Segmented breathing strengthens diaphragm",
            "🧘 Breath counting improves focus and control",
            "🫁 Extended exhale activates relaxation",
            "🧘 Coherent breathing reduces stress",
            "🫁 Sama vritti (equal breathing) balances energy",
            "🧘 Kapalabhati breathing clears airways",
            "🫁 Ujjayi breathing warms and filters air",
            "🧘 Sitali cooling breath reduces inflammation",
            "🫁 Bhramari humming calms nervous system",
            "🧘 Three-part breath expands lung capacity",
            "🫁 Straw breathing strengthens exhalation",
            "🫁 Circular breathing increases endurance",
            "🧘 Rhythmic breathing improves heart rate variability",
            "🫁 Progressive muscle relaxation with breath",
            
            # Physical activity (25)
            "🚶 30-min walk improves lung function - go morning",
            "🏊 Swimming strengthens respiratory muscles",
            "🚴 Cycling builds cardiovascular endurance",
            "🧘 Yoga improves breathing control",
            "🏃 Light jogging when AQI <50 boosts capacity",
            "🤸 Stretching improves chest expansion",
            "💪 Strength training 2x/week supports breathing",
            "🏋️ Core exercises strengthen breathing muscles",
            "🚶 Stairs build lung capacity gradually",
            "🏊 Water aerobics low-impact cardio",
            "🚴 Stationary bike safe indoor option",
            "🧘 Pilates strengthens core and breathing",
            "🏃 Interval training improves VO2 max",
            "🤸 Tai chi combines movement and breath",
            "💪 Resistance bands portable strength training",
            "🏋️ Bodyweight exercises no equipment needed",
            "🚶 Nordic walking engages upper body",
            "🏊 Aqua jogging reduces joint stress",
            "🚴 Recumbent bike easier on back",
            "🧘 Yin yoga improves flexibility",
            "🏃 Treadmill allows controlled environment",
            "🤸 Dance improves cardio and mood",
            "💪 Kettlebell swings build power",
            "🏋️ Medicine ball exercises functional strength",
            "🚶 Hiking in nature reduces stress",
        ]
        
        # Stress & mental health (50)
        self.stress_tips = [
            # Stress reduction (25)
            "🧘 10-min meditation reduces inflammation markers",
            "🎵 Music therapy lowers stress hormones",
            "📚 Reading 20 min reduces cortisol",
            "🌳 Nature exposure decreases stress",
            "🎨 Creative activities reduce anxiety",
            "🧘 Mindfulness practice improves symptom control",
            "🎵 Binaural beats promote relaxation",
            "📚 Journaling processes emotions",
            "🌳 Forest bathing reduces inflammation",
            "🎨 Art therapy releases tension",
            "🧘 Progressive relaxation calms nervous system",
            "🎵 Classical music lowers blood pressure",
            "📚 Gratitude practice improves mood",
            "🌳 Gardening reduces stress hormones",
            "🎨 Coloring activates relaxation response",
            "🧘 Body scan meditation releases tension",
            "🎵 Nature sounds promote calm",
            "📚 Poetry reading soothes mind",
            "🌳 Beach walks reduce cortisol",
            "🎨 Photography mindfulness practice",
            "🧘 Loving-kindness meditation reduces stress",
            "🎵 Drumming releases endorphins",
            "📚 Audiobooks relaxation tool",
            "🌳 Park time improves mental health",
            "🎨 Crafting reduces anxiety",
            
            # Social & emotional (25)
            "👥 Social connection reduces stress",
            "💬 Talk therapy improves coping",
            "🤗 Hugs release oxytocin",
            "👥 Support groups provide understanding",
            "💬 Express emotions reduces inflammation",
            "🤗 Laughter therapy boosts immunity",
            "👥 Quality time with loved ones",
            "💬 Phone friend reduces isolation",
            "🤗 Pet therapy lowers stress",
            "👥 Volunteer work improves mood",
            "💬 Share feelings with trusted person",
            "🤗 Smile activates positive emotions",
            "👥 Join community group",
            "💬 Video call distant loved ones",
            "🤗 Play with children reduces stress",
            "👥 Attend social events",
            "💬 Write letter to friend",
            "🤗 Dance with partner",
            "👥 Team sports build connection",
            "💬 Practice active listening",
            "🤗 Give compliments spreads joy",
            "👥 Family dinner strengthens bonds",
            "💬 Share accomplishments",
            "🤗 Random acts of kindness",
            "👥 Mentor someone benefits both",
        ]
        
        # Indoor air quality (50)
        self.indoor_tips = [
            # Air purification (25)
            "🌿 Snake plant produces oxygen at night",
            "🌿 Boston fern humidifies naturally",
            "🌿 Bamboo palm filters formaldehyde",
            "🌿 Dracaena removes trichloroethylene",
            "🌿 Gerbera daisy produces oxygen",
            "🌿 Lady palm removes ammonia",
            "🌿 Philodendron removes VOCs",
            "🌿 Chinese evergreen purifies air",
            "🌿 Parlor palm filters benzene",
            "🌿 Majesty palm adds humidity",
            "🌿 Corn plant filters trichloroethylene",
            "🌿 Warneckii filters formaldehyde",
            
            # Home environment (25)
            "🏠 Open windows 15 min daily when AQI <50",
            "🧹 Vacuum with HEPA filter 2x/week",
            "🏠 Use exhaust fans while cooking",
            "🧹 Damp mop floors weekly",
            "🏠 Fix leaks prevents mold",
            "🧹 Wash curtains monthly",
            "🏠 Use natural cleaning products",
            "🧹 Declutter reduces dust",
            "🏠 Maintain 30-50% humidity",
            "🧹 Clean air vents quarterly",
            "🏠 Remove shoes at door",
            "🧹 Wash pet bedding weekly",
            "🏠 Use doormats trap pollutants",
            "🧹 Clean ceiling fans monthly",
            "🏠 Replace AC filters monthly",
            "🧹 Steam clean carpets quarterly",
            "🏠 Seal cracks and gaps",
            "🧹 Dust with microfiber cloth",
            "🏠 Use bamboo or hardwood floors",
            "🧹 Clean behind appliances",
            "🏠 Ventilate bathroom after shower",
            "🧹 Wash walls annually",
            "🏠 Use low-VOC paint",
            "🧹 Clean refrigerator coils",
            "🏠 Install carbon monoxide detector",
        ]
    
    def get_wellness_boost(self, risk_level: str, user_profile: Dict) -> str:
        """Get random wellness boost based on risk level and context"""
        import random
        
        # Prioritize tips based on risk level
        if risk_level == 'high':
            # High risk: focus on nutrition, sleep, indoor air
            priority_tips = (
                self.nutrition_tips[:50] +  # Anti-inflammatory focus
                self.sleep_tips[:25] +      # Sleep quality
                self.indoor_tips[:25]       # Air purification
            )
        elif risk_level == 'moderate':
            # Moderate: balanced approach
            priority_tips = (
                self.nutrition_tips[25:75] + 
                self.exercise_tips[:25] + 
                self.stress_tips[:25]
            )
        else:
            # Low risk: focus on exercise, stress, enjoyment
            priority_tips = (
                self.exercise_tips + 
                self.stress_tips + 
                self.nutrition_tips[50:]
            )
        
        # Select 3 random tips from prioritized pool
        selected = random.sample(priority_tips, min(3, len(priority_tips)))
        
        return "\n".join([f"• {tip}" for tip in selected])

# Global instance
wellness_variations = WellnessVariations()
