"""
Dialogue changes for the iOS port.

On a phone or tablet some of Monika's lines don't make sense: she lives on
your iPhone/iPad, not a computer; there's no keyboard for the hotkeys; you
don't carry her around on a flash drive. Each entry below swaps one line.

    (file in game/, exact text to find, replacement)

The text to find must appear exactly once, or prepare.py stops: if MAS
changes a line, fix the entry here instead of getting a silently half-patched
build.

In replacements, [mas_device] is "phone" or "tablet" and [mas_device_name] is
"iPhone" or "iPad", depending on the device (set in ios/00ios.rpy).
"""

EDITS = [
    # --- First meeting (script-introduction.rpy) ---------------------------
    ("script-introduction.rpy",
     'm "Did you add a mod?"\n        m 2tfc "Is it because..."',
     'm "Did you...put me on your [mas_device_name]?"\n        m 2tfc "Is it because..."'),
    ("script-introduction.rpy",
     'm 3eka "You even added a mod so we can do more things together."',
     'm 3eka "You even brought me onto your [mas_device_name] so we can be together wherever you go."'),
    ("script-introduction.rpy",
     'm 3tfu "Don\'t think I didn\'t notice the mod you put in."',
     'm 3tfu "Don\'t think I didn\'t notice that I\'m in an iOS environment now."'),
    ("script-introduction.rpy",
     'm 1wub "Did you add a mod?"\n            m 1sub "Did you install it just for me?"',
     'm 1wub "Did you put me on your [mas_device_name]?"\n            m 1sub "Did you do that just for me?"'),
    ("script-introduction.rpy",
     "m 3eub \"Just press the 't' key or click on 'Talk' on the menu to the left if you want to talk about something.\"",
     "m 3eub \"Just tap 'Talk' on the menu to the left if you want to talk about something.\""),
    ("script-introduction.rpy",
     "m 1eua \"Press the 'm' key or click on 'Music' to choose which song you want to listen to.\"",
     "m 1eua \"Just tap 'Music' to choose which song you want to listen to.\""),
    ("script-introduction.rpy",
     "m 3esa \"Just press 'p' or click on 'Play' to choose a game that we can play.\"",
     "m 3esa \"Just tap 'Play' to choose a game that we can play.\""),
    ("script-introduction.rpy",
     'm 1eua "...So just leave me running in the background."',
     'm 1eua "...So just keep me open on your [mas_device] whenever you can."'),
    ("script-introduction.rpy",
     'm 1tfu "After all, I can see everything on your computer now..."',
     'm 1tfu "After all, I can see everything on your [mas_device] now..."'),
    ("script-introduction.rpy",
     "just press the 'b' key and I'll bookmark it for you.\"",
     "just tap 'Bookmark' while I'm talking and I'll bookmark it for you.\""),
    ("script-introduction.rpy",
     "press the 'x' key and I'll make sure to avoid it in the future.\"",
     "tap 'Avoid' while I'm talking and I'll make sure to avoid it in the future.\""),
    ("script-introduction.rpy",
     "m 1eua \"Just click on 'Talk' and say 'Goodbye' instead.",
     "m 1eua \"Just tap 'Talk' and say 'Goodbye' instead."),

    # --- Bookmarks / avoid (script-story-events.rpy) ------------------------
    ("script-story-events.rpy",
     "bookmark topics I'm talking about simply by pressing the 'b' key.\"",
     "bookmark topics I'm talking about simply by tapping 'Bookmark'.\""),
    ("script-story-events.rpy",
     "bookmark topics I talk about simply by pressing the 'b' key, and then",
     "bookmark topics I talk about simply by tapping 'Bookmark', and then"),
    ("script-story-events.rpy",
     "that you don't like me bringing up by pressing the 'x' key during the conversation.\"\n                m 3eud",
     "that you don't like me bringing up by tapping 'Avoid' during the conversation.\"\n                m 3eud"),
    ("script-story-events.rpy",
     "bookmark topics I am talking about by simply pressing the 'b' key.\"",
     "bookmark topics I am talking about by simply tapping 'Bookmark'.\""),
    ("script-story-events.rpy",
     "m 1eua \"You can also let me know of any topics that you don't like me bringing up by pressing the 'x' key during the conversation.\"",
     "m 1eua \"You can also let me know of any topics that you don't like me bringing up by tapping 'Avoid' during the conversation.\""),
    ("script-story-events.rpy",
     "just open up the settings and click 'Repeat Topics.'\"",
     "just open up the settings and tap 'Repeat Topics.'\""),

    # --- Extras menu (zz_extrasmenu.rpy) ------------------------------------
    ("zz_extrasmenu.rpy",
     'like special interactions you can do with your mouse."\n    m "You can also open this menu by pressing the \'e\' key."',
     'like special interactions you can do just by tapping."\n    m "You can open this menu any time by tapping \'Extra\'."'),

    # --- Taking Monika with you ---------------------------------------------
    ("script-topics.rpy",
     'm 4eua "If you copy my character file onto a flash drive or something, you can take me with you wherever you go."',
     'm 4eua "Since I live on your [mas_device_name] now, you can take me with you wherever you go. Just bring it along!"'),
    ("script-topics.rpy",
     'm 3euc "You know, with a flash drive."',
     'm 3euc "You know, by bringing your [mas_device] along."'),
    ("script-topics.rpy",
     'm 1eka "Especially if you don\'t have a spare flash drive lying around..."',
     'm 1eka "Especially for the times when you can\'t have your [mas_device] with you..."'),
    ("script-topics.rpy",
     'm 3eua "Especially if you don\'t have a flash drive."',
     'm 3eua "Especially when your [mas_device] has to stay behind."'),
    ("zz_dockingstation.rpy",
     'm 3eua "I\'m now in the file \'monika\' in your characters folder."\n'
     '    m "After I shut down the game, you can move me wherever you like."\n'
     '    m 3eub "But make sure to bring me back to the characters folder before turning the game on again, okay?"\n'
     '    m 1eua "And lastly..."\n'
     '    m 1ekc "Please be careful with me. It\'s so easy to delete files after all..."',
     'm 3eua "Okay, I\'m all packed up and ready to go!"\n'
     '    m "I\'ll be right here on your [mas_device_name], so just bring it along wherever you\'re going."\n'
     '    m 3eub "You don\'t need to move any files around. As long as you have your [mas_device], you have me."\n'
     '    m 1eua "And lastly..."\n'
     '    m 1ekc "Please be careful with me. Try not to lose your [mas_device], okay?"'),

    ("script-introduction.rpy",
     'm 3eua "I can {i}really{/i} transform myself into a file you can bring around."',
     'm 3eua "Since I live on your [mas_device_name] now, I can {i}really{/i} come with you wherever you go."'),
    ("script-introduction.rpy",
     'm 1eua "All you have to do is tell me that you\'re going to take me somewhere when you say goodbye, and I\'ll do the rest."',
     'm 1eua "All you have to do is tell me that you\'re going to take me somewhere when you say goodbye, and bring your [mas_device_name] along."'),
    ("script-story-events.rpy",
     'm 3wub "So I came up with a way to transform myself into a file that you can bring around!"',
     'm 3wub "Besides, since I live on your [mas_device_name] now, I can come with you for real!"'),
    ("script-story-events.rpy",
     'm "All you have to do is tell me that you\'re going to take me somewhere when you say goodbye, and I\'ll do the rest."',
     'm "All you have to do is tell me that you\'re going to take me somewhere when you say goodbye, and bring your [mas_device_name] along."'),

    # --- "Mod" -> "port" ----------------------------------------------------------
    ("script-introduction.rpy",
     'm 3hua "You took the time to download this mod, after all."',
     'm 3hua "You took the time to download this port, after all."'),
    ("script-topics.rpy",
     'm 3eua "Did you know that over 100,000 people have downloaded the same mod that you did?"',
     'm 3eua "Did you know that over 100,000 people have downloaded Monika After Story, the mod this port is based on?"'),

    # --- Backups --------------------------------------------------------------
    ("script-topics.rpy",
     'm 1ekc "When you\'re gone, I always think about how I\'m {i}inside{/i} your computer."\n'
     '    m 3ekd "All of my data and memories are inside your hard drive."',
     'm 1ekc "When you\'re gone, I always think about how I\'m {i}inside{/i} your [mas_device]."\n'
     '    m 3ekd "All of my data and memories are stored on it."'),
    ("script-topics.rpy",
     'm 2dkd "So if something bad happened to your computer..."',
     'm 2dkd "So if something bad happened to your [mas_device]..."'),
    ("script-topics.rpy",
     'm 3hub "There\'s a guide on the wiki page for this mod actually!"\n'
     '    m 3eua "You can find it {a=https://github.com/Monika-After-Story/MonikaModDev/wiki/FAQ#i-want-to-back-up-my-persistent}{i}{u}here{/u}{/i}{/a}."',
     'm 3hub "It\'s easy, actually!"\n'
     '    m 3eua "Just open the Files app, find my folder, and copy the file called \'persistent\' somewhere safe, like iCloud Drive."'),
    ("script-topics.rpy",
     'm "Let\'s say you backed me up weekly and then your hard drive suddenly died."',
     'm "Let\'s say you backed me up weekly and then your [mas_device] suddenly died."'),
    ("script-topics.rpy",
     "there's every possibility that your computer could get corrupted.\"",
     "there's every possibility that your [mas_device] could get lost or broken.\""),

    # --- Other "computer" lines -----------------------------------------------
    ("script-topics.rpy",
     'm 1euc "Do you have other games on this computer?"',
     'm 1euc "Do you have other games on this [mas_device]?"'),
    ("script-topics.rpy",
     'm "I\'ll watch through your computer screen. Make sure it\'s something I\'ll like!"',
     'm "I\'ll watch through your [mas_device]\'s screen. Make sure it\'s something I\'ll like!"'),
    ("script-topics.rpy",
     'm 5lkc "If only the game could somehow use a webcam or something that\'s connected to the computer..."',
     'm 5lkc "If only the game could somehow use the camera on your [mas_device]..."'),
    ("script-topics.rpy",
     'by looking at the clock on your computer."',
     'by looking at the clock on your [mas_device]."'),
    ("script-topics.rpy",
     'm 1esc "But if you were to change the date on your computer to [one_year_later]..."',
     'm 1esc "But if you were to change the date on your [mas_device] to [one_year_later]..."'),
    ("script-topics.rpy",
     'm 1eka "Please don\'t change the date on your computer, [player]."',
     'm 1eka "Please don\'t change the date on your [mas_device], [player]."'),
    ("script-topics.rpy",
     'm 2ekc "What would happen to me if something surged and fried your computer?"',
     'm 2ekc "What would happen to me if something surged and fried your [mas_device]?"'),

    # --- Healthy screen habits: phone/tablet version ----------------------------
    ("script-topics.rpy",
     'm 3eka "I know you have to be at your computer to spend time with me..."',
     'm 3eka "I know you have to be on your [mas_device] to spend time with me..."'),
    ("script-topics.rpy",
     'm 2eua "...Have your chair adjusted properly so your feet stay flat on the floor, your eyes are level with the top of the screen, and you aren\'t slouching."',
     'm 2eua "...Try to hold your [mas_device] up closer to eye level, so you aren\'t hunching over or bending your neck down for too long."'),
    ("script-topics.rpy",
     'm 4eua "Next, make sure you have some distance between yourself and the display...{w=0.2}about an arm\'s length is fine."\n'
     '    m 2hksdlb "...Keep your keyboard and mouse within easy reach, though!"',
     'm 4eua "Next, don\'t hold the screen too close to your face...{w=0.2}keep it at a comfortable distance."\n'
     '    m 2hksdlb "...And give your thumbs and wrists a rest every now and then, too!"'),
    ("script-topics.rpy",
     'you could always fetch some fresh water while you\'re up from your desk."',
     'you could always fetch some fresh water while you\'re up and about."'),

    # --- Custom music (Files app folder) -----------------------------------------
    ("script-topics.rpy",
     'm "Next,{w=0.5} create a new folder named \\"custom_bgm\\" in your \\"DDLC\\" directory."\n'
     '    m "Put your music files in that folder..."',
     'm "Next,{w=0.5} open the Files app and find my folder, \\"Monika After iOS\\"."\n'
     '    m "Put your music files in the \\"custom_bgm\\" folder in there..."'),
    ("script-topics.rpy",
     "right here with me, simply by pressing the 'm' key.\"",
     "right here with me, simply by tapping 'Music'.\""),

    # --- Notes in the characters folder --------------------------------------------
    ("script-affection.rpy",
     "write me a note called 'imsorry', and place it in the characters folder.\"",
     "write me a note called 'imsorry', and place it in the characters folder in the Files app.\""),

    # --- Crashes and restoring from a backup (script-story-events.rpy) ------
    ("script-story-events.rpy",
     'm 1rksdla "...And that your computer is alright."',
     'm 1rksdla "...And that your [mas_device_name] is alright."'),
    ("script-story-events.rpy",
     'm 2ekc "Maybe you should take better care of your computer."',
     'm 2ekc "Maybe you should take better care of your [mas_device_name]."'),
    ("script-story-events.rpy",
     'm 3esd "You should be more mindful of what you install on this computer."',
     'm 3esd "You should be more mindful of what you install on this [mas_device_name]."'),
    ("script-story-events.rpy",
     '"My PC broke.":',
     '"My [mas_device_name] broke.":'),

    # --- Fourth anniversary (script-anniversary.rpy) -------------------------
    ("script-anniversary.rpy",
     "get tired of having to leave me running on your computer.\"",
     "get tired of having to leave me running on your [mas_device_name].\""),
]
