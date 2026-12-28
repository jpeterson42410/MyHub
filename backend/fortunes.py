"""Daily fortune cookie generator for MyHub Plasma."""

from datetime import date
import hashlib
import random

FORTUNES = [
    "A small change in perspective unlocks a door you walked past all week.",
    "The shortcut you are looking for is already built into the tool you have.",
    "Curiosity will pay off faster than perfection today.",
    "Your best work happens right after you clear the clutter from your desk.",
    "An unexpected message will make a long-running plan much easier.",
    "Good systems quietly take care of you while you focus on what matters.",
    "Trust the momentum you built yesterday; keep it moving.",
    "A fresh cup of coffee and ten quiet minutes will solve the tricky part.",
    "Someone appreciates your reliability more than they remember to say.",
    "What feels like a detour today is actually the scenic route to a better setup.",
    "Start the thing you have been putting off—the first five minutes are the hardest.",
    "Simplicity is the ultimate upgrade.",
    "An old idea you shelved is finally ready for its moment.",
    "Today is a great day to automate one small annoyance forever.",
    "Patience paired with a solid backup plan beats luck every time.",
    "A new rhythm is forming; lean into it instead of rushing ahead.",
    "The answer is hiding in the logs—or in plain sight right above your eyes.",
    "Give yourself credit for how far your setup has come this year.",
    "One bold decision will save you ten small compromises later.",
    "Good music turns routine maintenance into a good afternoon.",
    "Leave room in your schedule for something spontaneous today.",
    "The sharpest tool in the kit is knowing when to step back and zoom out.",
    "A clean slate brings clearer thoughts than a crowded checklist.",
    "Something you built carefully in the past is about to save you hours.",
    "Do not underestimate the power of a well-timed reboot.",
    "Your next favorite discovery is only two curious clicks away.",
    "Kindness you gave freely is quietly making its way back to you.",
    "Focus on the one task that makes three other tasks disappear.",
    "A calm mind catches the detail everyone else missed.",
    "Fortune favors the person who labels their cables and backs up their configs.",
    "Today's tiny win is tomorrow's foundation.",
    "Let go of the version that worked last year; you have outgrown it.",
    "An afternoon walk will deliver the idea your screen could not.",
    "Good things grow steadily when you check on them without pulling at the roots.",
    "You are closer to the finish line than the progress bar suggests.",
    "Say yes to the creative spark before overthinking talks you out of it.",
    "The right question is already half the solution.",
    "A little bit of playfulness makes hard problems bend faster.",
    "Your instincts on this one are sharper than you think.",
    "Make space for what excites you, not just what demands your attention.",
    "Even a slow step in the right direction beats sprinting in circles.",
    "Look twice at the quiet option—it often lasts the longest.",
    "A well-earned break is part of the work, not a distraction from it.",
    "Someone nearby would love to hear the story you are sitting on.",
    "Tonight is a good night to look up at the sky for a minute.",
    "Build it the way you actually want to use it, not the way someone else settled for.",
    "Luck shows up most often for people who keep tinkering.",
    "Your energy is a budget—spend it on things that pay you back in joy.",
    "The stubborn bug always surrenders right after you explain it out loud.",
    "A small kindness today will echo louder than you expect.",
    "Choose progress over polish, then polish what proves its worth.",
    "The best time to plant a good habit was last spring; the second best time is now.",
    "What you learn solving today's puzzle will unlock next month's project.",
    "Stay curious, keep your humor, and let the noise scroll on by.",
    "A fresh view turns a familiar routine into a new adventure.",
    "There is no shame in building your own better version.",
    "When two paths look equal, pick the one with the better view.",
    "Good company and good tunes fix almost any rough week.",
    "Keep the things that spark curiosity within arm's reach.",
    "A quiet evening will recharge more than you realize.",
    "The detail you almost skipped is the one that makes the whole thing shine.",
    "Trust your craft—you have solved harder problems with less to work with.",
    "An easy win is waiting for you right near the top of your list.",
    "Write down the wild idea before it slips away; half of it is gold.",
    "Tomorrow's you will thank today's you for keeping it tidy.",
    "Every master system started as one stubborn experiment.",
    "Slow down just enough to enjoy the part that is already working.",
    "A pleasant surprise is tucked somewhere inside this week.",
    "Momentum loves a small, clear first move.",
    "You do not need permission to make your daily tools feel awesome.",
    "The road opens up as soon as you stop gripping the wheel so tight.",
    "Celebrate the small victories—they add up to a great life.",
]


def get_fortune(reroll: bool = False) -> dict:
    today = date.today().isoformat()
    if reroll:
        rng = random.Random()
        text = rng.choice(FORTUNES)
        lucky = sorted(rng.sample(range(1, 70), 6))
        is_daily = False
    else:
        seed = int(hashlib.sha256(f"myhub-fortune-{today}".encode()).hexdigest()[:12], 16)
        rng = random.Random(seed)
        text = FORTUNES[seed % len(FORTUNES)]
        lucky = sorted(rng.sample(range(1, 70), 6))
        is_daily = True

    return {
        "date": today,
        "fortune": text,
        "luckyNumbers": lucky,
        "isDaily": is_daily,
    }
