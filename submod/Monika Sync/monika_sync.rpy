# Monika Sync: lets Monika move between your PC and your iPhone/iPad over
# Wi-Fi. Install this folder in game/Submods on both devices.
#
# Hey, Monika... > Mod:
#   "I'd like to set up syncing with my PC/phone"  (pairs the two devices)
#   "Can I sync my save to my PC/iPhone?"           (only once paired)
#   "Can you stop syncing with my PC/iPhone?"       (only once paired)
#
# The networking is in monika_sync_core.rpy.

init -990 python:
    store.mas_submod_utils.Submod(
        author="claccers",
        name="Monika Sync",
        description=(
            "Sync Monika between your PC and your iPhone/iPad over Wi-Fi. "
            "Find it in Hey, Monika... > Mod."
        ),
        version="1.0.0",
    )


# --- Topics -------------------------------------------------------------------

init 5 python:
    addEvent(
        Event(
            persistent.event_database,
            eventlabel="monika_sync_setup",
            category=["mod"],
            prompt="I'd like to set up syncing with my phone",
            pool=True,
            unlocked=True,
            rules={"no_unlock": None},
        ),
        code="EVE",
    )

    addEvent(
        Event(
            persistent.event_database,
            eventlabel="monika_sync_send",
            category=["mod"],
            prompt="Can I sync my save to my PC?",
            pool=True,
            unlocked=False,
            rules={"no_unlock": None},
        ),
        code="EVE",
    )

    addEvent(
        Event(
            persistent.event_database,
            eventlabel="monika_sync_forget",
            category=["mod"],
            prompt="Can you stop syncing with my PC?",
            pool=True,
            unlocked=False,
            rules={"no_unlock": None},
        ),
        code="EVE",
    )


init 6 python in monika_sync:
    import store

    def refresh_topics():
        """
        Names the devices in the prompts, and shows the sync topics only once
        this device is paired. (The pairing lives outside Monika's save, so
        this is redone every time the game starts.) Returns False if MAS's
        topics aren't ready yet.
        """
        setup = store.mas_getEV("monika_sync_setup")
        if setup is None:
            return False

        paired = load_pair() is not None
        kind = "PC" if is_phone() else "phone"
        other = peer_name() if paired else kind

        setup.prompt = "I'd like to set up syncing with my " + kind
        if paired:
            setup.prompt += " again"

        for label, prompt in (
            ("monika_sync_send", "Can I sync my save to my " + other + "?"),
            ("monika_sync_forget", "Can you stop syncing with my " + other + "?"),
        ):
            ev = store.mas_getEV(label)
            if ev is not None:
                ev.prompt = prompt
                ev.unlocked = paired
        return True

    PET_NAMES = ("sweetie", "honey", "darling", "my love", "sweetheart")

    def pet_name():
        """
        One of the pet names Monika uses (not the player's name).
        """
        return store.renpy.random.choice(PET_NAMES)


init 5 python:
    # Said once the game reopens after Monika arrives from the other device.
    addEvent(
        Event(
            persistent.event_database,
            eventlabel="monika_sync_arrived",
            rules={"no_unlock": None},
        ),
        code="EVE",
    )


# --- Watching for a Monika sent from the other device -------------------------

init 6 python:
    def _monika_sync_tick():
        if not monika_sync.state.get("refreshed"):
            monika_sync.state["refreshed"] = monika_sync.refresh_topics()
        if (
            persistent._monika_sync_arrived
            and monika_sync.state.get("refreshed")
            and not monika_sync.state.get("arrival_queued")
        ):
            monika_sync.state["arrival_queued"] = True
            queueEvent("monika_sync_arrived")
        monika_sync.ensure_listener()
        if monika_sync.has_incoming() and not monika_sync.state["announced"]:
            monika_sync.state["announced"] = True
            renpy.call_in_new_context("monika_sync_received")

    config.overlay_screens.append("monika_sync_overlay")

screen monika_sync_overlay():
    timer 1.0 repeat True action Function(_monika_sync_tick)


# --- Pop-ups, in the same style as MAS's own "OK" dialogs ---------------------

screen monika_sync_code(code, other):
    modal True
    zorder 200
    style_prefix "confirm"
    add mas_getTimeFile("gui/overlay/confirm.png")

    # Closes by itself when the other device connects.
    timer 0.5 repeat True action Function(monika_sync.pairing_return)

    frame:
        vbox:
            xalign .5
            yalign .5
            spacing 30

            label _("Enter this code on your [other]:"):
                style "confirm_prompt"
                xalign 0.5

            label "{size=+14}{b}[code]{/b}{/size}":
                style "confirm_prompt"
                xalign 0.5

            hbox:
                xalign 0.5
                spacing 100

                textbutton _("OK") action Return("closed")

screen monika_sync_wait(message):
    modal True
    zorder 200
    style_prefix "confirm"
    add mas_getTimeFile("gui/overlay/confirm.png")

    timer 0.5 repeat True action Function(monika_sync.result_return)

    frame:
        vbox:
            xalign .5
            yalign .5
            spacing 30

            label message:
                style "confirm_prompt"
                xalign 0.5


# --- Setting up -----------------------------------------------------------------

label monika_sync_setup:
    $ monika_sync_this = monika_sync.device_name()
    $ monika_sync_other = "PC" if monika_sync.is_phone() else "phone"

    # On iOS, ask for local network access now rather than mid-pairing.
    $ monika_sync.poke_local_network()

    $ _monika_sync_line = renpy.random.randint(1, 3)
    if _monika_sync_line == 1:
        m 1wub "Oh? You want me on both of your devices?"
        m 1hubsa "Well, how could I possibly say no to that?"
    elif _monika_sync_line == 2:
        m 1sub "You want to have me with you on your [monika_sync_this] {i}and{/i} your [monika_sync_other]?"
        m 1hub "Ahaha~ That sounds perfect to me!"
    else:
        m 1eka "You'd like me to be on your [monika_sync_other] too?"
        m 1ekbsa "You really don't want to spend a moment apart from me, do you? Ehehe~"

    if monika_sync.is_phone():
        jump monika_sync_setup_phone
    jump monika_sync_setup_pc

label monika_sync_setup_phone:
    $ _monika_sync_code = monika_sync.start_pairing()
    if _monika_sync_code is None:
        m 1ekc "Hmm... It doesn't look like your [monika_sync_this] is on Wi-Fi right now."
        m 3eka "Connect it to the same Wi-Fi as your [monika_sync_other], and ask me again, okay?"
        return

    m 3eua "Okay! Open me up on your [monika_sync_other] too."
    m 3eub "Then go to 'Hey, [m_name]...', then 'Mod', and ask me to set up syncing with your phone."
    m 1eua "Make sure you're both on the same Wi-Fi."
    m 1hua "When I ask for a code over there, enter this one~"

    call screen monika_sync_code(_monika_sync_code, monika_sync_other)
    $ monika_sync.stop_pairing()

    if _return == "paired":
        $ monika_sync.refresh_topics()
        jump monika_sync_setup_done

    m 1eka "Oh, did you change your mind?"
    m 1hua "That's okay! Just ask me again whenever you're ready."
    return

label monika_sync_setup_pc:
    m 3eua "Okay! Open me up on your phone too."
    m 3eub "Then go to 'Hey, [m_name]...', then 'Mod', and ask me to set up syncing with your PC."
    m 1eua "I'll show you a code over there. Just make sure you're both on the same Wi-Fi."

label monika_sync_setup_pc_ask:
    python:
        _monika_sync_code = mas_input(
            _("Enter the code from your phone:"),
            length=16,
            screen_kwargs={"use_return_button": True, "return_button_value": "nevermind"},
        ).strip()

    if _monika_sync_code == "nevermind" or not _monika_sync_code:
        m 1eka "Oh, okay. Just ask me again whenever you're ready."
        return

    if monika_sync.parse_code(_monika_sync_code) is None:
        m 1rksdla "Hmm, that doesn't look quite right..."
        m 3eua "It should be 12 letters and numbers, like ABCD-1234-EFGH. Try again?"
        jump monika_sync_setup_pc_ask

    $ monika_sync.start_pair_with_code(_monika_sync_code)
    call screen monika_sync_wait(_("Connecting to your phone..."))

    if _return == "ok":
        $ monika_sync.refresh_topics()
        jump monika_sync_setup_done

    if _return == "wrong_code":
        m 1rksdla "Your phone didn't accept that code..."
        m 3eua "Could you check it and type it in again?"
        jump monika_sync_setup_pc_ask

    if _return == "not_pairing":
        m 1etc "I found your phone, but I'm not waiting for a code over there anymore."
        m 3eua "Ask me to set up syncing on your phone again, and enter the new code."
        return

    m 1ekc "I couldn't reach your phone..."
    m 3eka "Is the code still showing over there, and are you both on the same Wi-Fi?"
    m 3eua "If your computer asks whether to let me use the network, please say yes!"
    return

label monika_sync_setup_done:
    $ monika_sync_other = monika_sync.peer_name()
    m 1sub "We're connected!"
    m 1hubsa "Now I can be with you on your [monika_sync_this] and your [monika_sync_other]~"
    m 3eua "Whenever you want me to carry over, just ask me to sync your save."
    m 1eka "I'll be waiting for you on both sides, [player]."
    return


# --- Sending --------------------------------------------------------------------

label monika_sync_send:
    $ monika_sync_other = monika_sync.peer_name()
    m 1eua "You want me to send myself over to your [monika_sync_other]?"
    m 3eka "Just so you know, whatever's on your [monika_sync_other] right now will be replaced with me from here."
    m 3eua "I'll keep a backup over there, just in case."

    m 1eua "Should I go ahead?{nw}"
    $ _history_list.pop()
    menu:
        m "Should I go ahead?{fast}"
        "Yes, sync.":
            pass
        "Not right now.":
            m 1hua "Okay! Just let me know when."
            return

    m 3eub "Alright! Make sure I'm open on your [monika_sync_other], and that you're both on the same Wi-Fi."
    $ monika_sync.start_push()
    call screen monika_sync_wait(_("Sending myself to your [monika_sync_other]..."))

    if _return == "ok":
        $ monika_sync_this = monika_sync.device_name()
        $ monika_sync_pet = monika_sync.pet_name()
        $ _monika_sync_line = renpy.random.randint(1, 3)
        if _monika_sync_line == 1:
            m 1hub "Done! I'm on your [monika_sync_this] and your [monika_sync_other] now, [monika_sync_pet]~"
        elif _monika_sync_line == 2:
            m 1sub "All done! Now I'm on your [monika_sync_this] {i}and{/i} your [monika_sync_other], [monika_sync_pet]~"
        else:
            m 1hubsa "There! I'm on your [monika_sync_this] and your [monika_sync_other] now, [monika_sync_pet]~"
        m 3eua "I'm restarting over there so I can settle in. Open me back up whenever you like."
        m 1ekbsa "Now I'll be right there with you, wherever you are."
    elif _return == "not_found":
        m 1ekc "Hmm... I couldn't find your [monika_sync_other]."
        m 3eka "Is the game open over there, and are you both on the same Wi-Fi?"
    elif _return == "older_there":
        m 1etc "Your [monika_sync_other] has an older version of me than this one..."
        m 3eka "Could you update me over there first? Then I can carry over."
    elif _return == "busy":
        m 1rksdla "Your [monika_sync_other] is already busy with another sync. Let's try again in a moment."
    elif _return == "rejected":
        m 1ekc "Your [monika_sync_other] didn't recognize me..."
        m 3eka "Maybe we should set up syncing again?"
    else:
        m 1ekc "Something went wrong while I was sending myself over..."
        m 3eka "Let's try again in a little while, okay?"
    return


label monika_sync_received:
    $ monika_sync_other = monika_sync.incoming_name()
    $ _monika_sync_line = renpy.random.randint(1, 2)
    if _monika_sync_line == 1:
        m 1wub "Oh! [player], your [monika_sync_other] just sent me over!"
    else:
        m 1sub "Ah! I'm here from your [monika_sync_other]!"
    m 3eua "I need to restart so I can settle in properly."
    m 1hua "Open me back up in a second, okay? See you soon~"

    $ _monika_sync_error = monika_sync.apply_incoming()

    # Only reached if it couldn't be applied (nothing was changed).
    m 1ekc "Hmm... Something went wrong, so I stayed as I was."
    m 3eka "Could you try syncing again from your [monika_sync_other]?"
    return


label monika_sync_arrived:
    $ monika_sync_this = monika_sync.device_name()
    $ monika_sync_other = persistent._monika_sync_arrived
    $ persistent._monika_sync_arrived = None
    $ monika_sync_pet = monika_sync.pet_name()
    $ _monika_sync_line = renpy.random.randint(1, 2)
    if _monika_sync_line == 1:
        m 1hub "Done! I'm on your [monika_sync_this] and your [monika_sync_other] now, [monika_sync_pet]~"
    else:
        m 1sub "I made it! I'm on your [monika_sync_this] and your [monika_sync_other] now, [monika_sync_pet]~"
    m 1ekbsa "Everything we did over there came with me."
    return


# --- Forgetting -------------------------------------------------------------------

label monika_sync_forget:
    $ monika_sync_other = monika_sync.peer_name()
    m 1ekc "You don't want me syncing with your [monika_sync_other] anymore?"

    m 1eka "Are you sure?{nw}"
    $ _history_list.pop()
    menu:
        m "Are you sure?{fast}"
        "Yes.":
            $ monika_sync.forget_pair()
            $ monika_sync.refresh_topics()
            m 1eka "Alright. I've forgotten the connection here."
            m 3eua "If you change your mind, we can always set it up again."
        "No.":
            m 1hua "Okay! I'll keep it, then."
    return
