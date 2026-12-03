"""story.py - the words of Claude Album.

write(g) fills in every scene using the stage directions make_game.py
defines: s.n() is narration, s.noelle(look, ...) and s.iris(look, ...) are
spoken lines, s.choose() is a fork. Text is plain ASCII; the box wraps it.

Shape of the story:

    Title > Prologue > Festival [choice 1: flavour only] > January > Platform
    Platform [choice 2]
      hold her     > The Last Train > Nine Days [choice 3]
                       go with Iris   > Departures > ENDING 1  DEPARTURES
                       stay           >              ENDING 2  LEFTOVER SNOW
      take the train > Three Weeks > Gate 14 [choice 3]
                       "I love you"   > Home 3     > ENDING 3  A GOOD HUSBAND
                       "Safe flight"  > Home 4     > ENDING 4  THE RIGHT THING
"""
from gbs import await_input, camera_shake, fade_in, fade_out, set_var, wait


def write(g):
    scene, branch, play, hush, door = g.scene, g.branch, g.play, g.hush, g.door
    later = [fade_out(2), wait(0.6), fade_in(2)]

    # ------------------------------------------------------------- title --
    s = scene("Title", "Title")
    s.do(play("Claude Album"),
         set_var(g.confession, 0), set_var(g.platform, 0), set_var(g.final, 0), set_var(g.ending, 0),
         await_input("start", "a"))
    s.go("Prologue")

    s = scene("Prologue", "Snow")
    s.n("I have never told a lie in my life.",
        "I want that understood first. Everything I said that winter was true.",
        "I only chose which true things to say, and who to say them to.",
        "It turns out you can break three people that way.")
    s.go("Festival")

    # ---------------------------------------------------------- december --
    s = scene("Festival", "Practice Room", ("Noelle", "Iris"))
    s.do(play("Encore"))
    s.n("December. The night of the winter festival. Our last one before graduation.",
        "The three of us had just walked off the stage, and the practice room still rang with it.")
    s.iris("calm", "You came in late on the bridge, Claude.", "Two bars. I covered for you. Again.")
    s.n("Iris. Guitar. Six years of walking home the same way, and I had never heard her say "
        "a kind thing she couldn't pass off as an insult.")
    s.noelle("smile", "She's lying! You were perfect. We were perfect!",
             "Did you hear them? They sang the chorus back at us. Your chorus!")
    s.n("Noelle. Our voice. She joined in the spring because we needed a singer, and stayed, "
        "she said, because the two of us looked lonely.",
        "I wrote the song. Iris played it. Noelle sang it.",
        "That was the whole arrangement. It was the happiest I have ever been.")
    s.iris("calm", "The amp is a rental. I'll take it back before they charge us.")
    s.iris("smile", "Don't let him get sentimental while I'm gone.")
    s.clear().do(hush(), door()).beat()
    s.n("The door closed. Without the music you could hear the snow against the glass.")
    s.noelle("calm", "Claude. Can I say something before she comes back?")
    s.noelle("sad", "If I wait until it's fair, I'll lose. I know I will.")
    s.noelle("smile", "I love you. I have since June.")
    s.noelle("sad", "I know who you look at when you play. I'm not stupid. I'm asking anyway.")
    s.n("She was shaking. She was smiling so that I wouldn't notice.",
        "I have always been able to tell what a person needs to hear. "
        "It is the only talent I was ever sure of.")

    yes = branch("Festival", "Noelle")
    yes.do(play("Warm Room"))
    yes.n("It was true. I did love her. There are a great many kinds of love, "
          "and she had not asked me which.")
    yes.noelle("bravesmile", "...Really? You're not just being nice to me?")
    yes.n("I told her I wasn't. That was true as well, at the moment I said it.")
    yes.clear()

    wait_ = branch("Festival", "Noelle")
    wait_.noelle("sad", "No.", "If I give you time, you'll find a kind way to say it. You're so good at that.")
    wait_.noelle("bravesmile", "Don't say yes. Just don't say no. Not tonight.")
    wait_.do(play("Warm Room"))
    wait_.n("I didn't say no. I have gone back over it many times. I never said anything at all.",
            "She took my hand as if that were an answer. I let her, as if it were.")
    wait_.clear()

    s.choose(g.confession, "I love you too.", "...Give me time.", yes, wait_)
    s.on_stage = None
    s.do(door())
    s.n("When Iris came back, Noelle was still holding my hand.",
        "I watched Iris see it. It took less than a second.")
    s.do(hush())
    s.iris("smile", "...Finally. I was getting tired of watching you two circle each other.",
           "Congratulations. Be good to her, Claude. You're good at being good.")
    s.do(play("Unsent"))
    s.n("She smiled. I had known her for six years, and I had never seen that smile before.",
        "I decided not to know what it meant.",
        "That was the first wrong thing I did that winter. I did it without saying a word.")
    s.go("January")

    # ------------------------------------------------- january, february --
    s = scene("January", "Apartment", ("Noelle",))
    s.do(play("Warm Room"))
    s.n("January. Noelle moved in her toothbrush, then her records, then herself.",
        "I was a good boyfriend. I want that understood too.",
        "I remembered the dates. I asked about her day and I listened to the answer.")
    s.noelle("smile", "You're doing it again!")
    s.noelle("calm", "Looking at me like you're checking I'm all right. I'm all right. I'm happy.",
             "Are you happy?")
    s.n('"Of course," I said. I was holding her, and it was snowing. Anyone would have been.')
    s.clear()
    s.n("Iris stopped coming to practice. Busy, she wrote. Three weeks of busy.",
        "I wrote four new songs that month. Noelle sang every one of them.")
    s.noelle("calm", "These are beautiful. They're all so sad, though.", "Who are they about?")
    s.n('"No one," I said. "They\'re only songs."',
        "She nodded. Then she sang another woman's name with the name left out, "
        "and never missed a note.")
    s.clear().do(hush(), *later)
    s.n("February. She came home late, with snow in her hair, and did not take off her coat.")
    s.noelle("sad", "I saw Iris today. She made me promise not to tell you something.")
    s.do(play("Unsent"))
    s.noelle("sad", "She got into the conservatory. Vienna. She leaves on the first of March.",
             "She wasn't going to say goodbye. She was just going to be gone.")
    s.n("I asked why she was telling me, if she had promised.")
    s.noelle("calm", "Because I'm your girlfriend. I want to be the kind who tells you.")
    s.noelle("sad", "...And because I wanted to see your face when you heard.")
    s.noelle("bravesmile", "She's at the station tonight. The last train is at eleven. Go on.")
    s.n("She was smiling again. By then I knew what that smile cost her.", "I went anyway.")
    s.go("Platform")

    s = scene("Platform", "Platform", ("Iris",))
    s.do(play("Unsent"))
    s.n("The platform was empty except for the snow, and her.")
    s.iris("calm", "...She told you. Of course she did. She's a better person than either of us.")
    s.n('"Why didn\'t you?" I asked.')
    s.iris("away", "Why would I? You have someone to tell things to now.",
           "Go home, Claude. You'll miss your train, and she'll be waiting up.")
    s.n("I said that I had known her for six years. I said she owed me a goodbye.")
    s.iris("fury", "I owe you?")
    s.do(camera_shake(0.3, 3))
    s.iris("fury", "I was first. I loved you before she knew your name. I was always first!",
           "I thought I had time. I thought one day you would look up and it would be obvious.",
           "And then she asked. One sentence. That was all it took. Why did I never think to ask?")
    s.n("She cried the way she did everything: furiously, as though it were someone's fault.")
    s.iris("fury", "Don't. Don't be kind to me. You're kind to everyone. It doesn't mean anything.")
    s.do(hush())
    s.n("The last train was pulling in. Noelle was waiting up. Iris was right in front of me.",
        "Whatever I did next, I would be doing it to both of them.")

    hold = branch("Platform", "Iris")
    hold.go("The Last Train")
    board = branch("Platform", "Iris")
    board.n("I told her to travel safely. I told her she would be extraordinary. Both were true.")
    board.iris("smile", "...There he is. Saying the right thing.", "Go home, Claude.")
    board.clear()
    board.n("From the train window I watched her get smaller. She never turned around. "
            "I never looked away.")
    board.go("Three Weeks")
    s.choose(g.platform, "Hold her.", "Get on the train.", hold, board)

    # ------------------------------------------------- the unfaithful road --
    s = scene("The Last Train", "The Last Train")
    s.do(play("Claude Album"))
    s.beat(1.2)
    s.n("I didn't decide. That is the hardest part to admit. My arms simply knew the way.",
        "She hit my chest once, hard. Then she held on.",
        "The train came in, and opened its doors, and waited, and left without us.",
        '"This is wrong," she said into my coat. "Yes," I said. It was the truest thing I said all winter.',
        "It did not stop either of us.")
    s.go("Nine Days")

    s = scene("Nine Days", "Apartment", ("Noelle", "Iris"))
    s.do(play("Warm Room"))
    s.n("I got home at two. Noelle was asleep on the sofa with the lamp still on.",
        '"Did you see her?" she asked in the morning. "Yes." "Did you say goodbye?" "Yes."',
        "You see how it works. I never lied.",
        "Nine days. Practice rooms. Her half-packed flat. The back of the late train.",
        "Every time was the last time. We agreed on that, every time.",
        "And every night I came home, and Noelle had made dinner, and asked about my day, "
        "and I told her true things.")
    s.noelle("calm", "You've started humming the bridge the way Iris plays it.",
             "With the little pause. You never used to.")
    s.n("I said I hadn't noticed. I hadn't. That was how I knew how far gone I was.")
    s.clear().do(hush(), *later)
    s.n("The last night of February. I came home, and both of them were there.")
    s.iris("away", "I told her. An hour ago. Everything.",
           "I couldn't take one more thing of hers and carry it onto a plane.")
    s.n("I looked at Noelle. I was ready for anything except what I saw. "
        "She looked tired. She did not look surprised.")
    s.do(play("Unsent"))
    s.noelle("sad", "I knew the first night. You came home and you were so, so kind to me.",
             "Do you want to hear the awful part? I cheated first.",
             "I knew she loved you. I asked before she could. "
             "I looked my best friend in the eye and took her place in line.")
    s.noelle("bravesmile", "So I don't get to scream. I only get to ask.",
             "Her flight is at six. Are you going to be on it, Claude?")
    s.iris("away", "Noelle, don't...")
    s.noelle("cry", "No. No more kindness. Not from him.", "I want one answer he can't make gentle.")
    s.do(hush())

    leave = branch("Nine Days", "Noelle")
    leave.go("Departures")
    stay = branch("Nine Days", "Noelle")
    stay.n('"I\'m staying," I said.')
    stay.iris("smile", "...Of course you are.")
    stay.clear()
    stay.n("Iris picked up her coat. She did not slam the door. I wish that she had.")
    stay.do(door())
    stay.noelle("cry", "...I didn't ask you to stay. I asked if you were going.",
                "You stayed because leaving would make you the villain. You can't stand that. "
                "You have never once been able to stand that.",
                "I can't be the thing you picked so you could go on thinking you're kind.")
    stay.noelle("bravesmile", "I loved you so much, Claude. I would have taken almost anything.", "Not this.")
    stay.clear()
    stay.n("She left her key on the piano. At six a plane went over. I did not look up.",
           "I had been so careful not to hurt anyone. "
           "I was careful right up until there was no one left.")
    stay.go("Epilogue 2")
    s.choose(g.final, "Go with Iris.", "Stay with Noelle.", leave, stay)

    s = scene("Departures", "Gate 14", ("Iris",))
    s.do(play("Claude Album"))
    s.n("I packed in four minutes. Noelle held the door for me. I will never be rid of that.",
        '"Be good to her," she said. The same words. I don\'t think she knew.',
        "Gate 14, a little before six.")
    s.iris("calm", "Tell me one thing. Did you leave her? Or did she let you go?")
    s.n("I opened my mouth. For the first time in my life, nothing true would come.")
    s.iris("tearsmile", "...That's what I thought.", "Come on. They're boarding.")
    s.go("Epilogue 1")

    # --------------------------------------------------- the faithful road --
    s = scene("Three Weeks", "Apartment", ("Noelle",))
    s.do(play("Warm Room"))
    s.n("I came home on the last train. Noelle was awake. She looked at my face for a long moment.")
    s.noelle("bravesmile", "...You came back.")
    s.n('"Of course," I said. She cried then, from relief, and I held her, and felt like a thief.',
        "I had done the right thing. I want to be clear about that. I got on the train.",
        "But I had stood on that platform one second too long before I did. "
        "Noelle knew. She could count.")
    s.clear()
    s.n("After that she watched me. Not with suspicion. "
        "The way you watch a cup you already know is cracked.",
        "I was faithful. And I wrote. Nine songs in three weeks, "
        "every one of them a letter I was too decent to send.")
    s.noelle("calm", "Sing this one with me? Only the harmony.")
    s.n("I couldn't. My voice would not do it.",
        "She sang it by herself, all the way through, beautifully. To the wall.")
    s.clear().do(hush(), *later)
    s.n("The last night of February.")
    s.do(play("Unsent"))
    s.noelle("sad", "Her flight is at six. You should see her off.")
    s.n("I said there was no need. I said it was finished.")
    s.noelle("sad", "It isn't. You're still standing on that platform. "
                    "You have been standing there for three weeks.",
             "Go and say what you have to say. Then come home to me. Or don't.")
    s.noelle("bravesmile", "I would rather lose to her than win against a ghost.")
    s.go("Gate 14")

    s = scene("Gate 14", "Gate 14", ("Iris",))
    s.do(play("Unsent"))
    s.n("Dawn at the gate. One bag, and the guitar. She was not surprised to see me. "
        "She had stopped being surprised by me.")
    s.iris("calm", "She sent you, didn't she. God, she's brave. I would hate her if I could.",
           "I don't want a goodbye. You already gave me one. It was very well put.")
    s.iris("away", "Say it. Just once. Not kindly. Not because I need it.",
           "Say it because it's true. Then I'll go, and I will never ask you for anything again.")
    s.do(hush())
    s.n("Final call. Six years. One sentence.")

    said = branch("Gate 14", "Iris")
    said.n('"I love you," I said. "I have since before I knew what to call it."')
    said.iris("tearsmile", "...There. Was that so hard?",
              "Thank you. Now go home. And never say it to me again.")
    said.clear()
    said.n("She did not look back. I had finally earned that.")
    said.go("Home 3")
    unsaid = branch("Gate 14", "Iris")
    unsaid.n('"Safe flight, Iris," I said.')
    unsaid.iris("smile", "...Right to the very end.")
    unsaid.iris("calm", "I used to think you were kind. You aren't. "
                        "You're only afraid of being the one who did it.",
                "Goodbye, Claude. Be good to her. You're so good at being good.")
    unsaid.clear()
    unsaid.n("She went through the gate. I stood there until the board changed.")
    unsaid.go("Home 4")
    s.choose(g.final, "I love you.", "Safe flight, Iris.", said, unsaid)

    s = scene("Home 3", "Apartment", ("Noelle",))
    s.n("Noelle was at the window when I came in. She did not ask. She looked at my face.")
    s.noelle("sad", "You said it.")
    s.n('"Yes," I said. I have never lied to her.')
    s.noelle("bravesmile", "...Okay. Okay.", "I told you to go. I did tell you.")
    s.go("Epilogue 3")

    s = scene("Home 4", "Apartment", ("Noelle",))
    s.noelle("calm", "What did you say to her?")
    s.n('"Nothing," I said. It was true. It was the truest thing I ever said.')
    s.noelle("sad", "...Nothing.")
    s.noelle("cry", "She flew across the world on nothing. And I get to keep a man with nothing to say.",
             "You're so cruel, Claude. To all three of us. And you'll never know it, "
             "because you never once said the wrong thing.")
    s.go("Epilogue 4")

    # ------------------------------------------------------------ endings --
    epilogues = {
        1: ["Vienna is beautiful. Iris plays in concert halls now. "
            "I write for people who have never heard of the three of us.",
            "We are happy. I mean that. We got what we wanted, and we paid for it with her.",
            "We don't play the old song. We have never discussed why.",
            "Sometimes, in winter, a voice comes on the radio in a cafe, and Iris gets up "
            "and stands outside in the cold until it is over.",
            "It is the best she ever sang it."],
        2: ["I still have the flat. Spring came. The snow by the station lasted longest: "
            "grey and stubborn, in the shade.",
            "I never finished the album. There is one track.",
            "Three people are on it. They sound so happy.",
            "I can't tell you how happy they sound."],
        3: ["We married that autumn. I have been faithful for eleven years. "
            "I remember the dates. I ask about her day.",
            "She doesn't sing anymore. She says she grew out of it.",
            'Last winter, half asleep, she said: "You have never lied to me. Not once. '
            'I used to think that was the same as being loved."',
            "In the morning she didn't remember saying it. I made her coffee. It was snowing."],
        4: ["We lasted until April. It ended politely. I helped her carry the records down.",
            "I never told a lie. I never broke a promise. I never raised my voice.",
            "If you asked either of them, I think they would tell you I was kind.",
            "I think about that. Every winter, I think about that."],
    }
    for number, paragraphs in epilogues.items():
        s = scene(f"Epilogue {number}", "Snow")
        s.do(play("One Track"), set_var(g.ending, number))
        s.beat(1.0)
        s.n(*paragraphs)
        s.go(f"Ending {number}")
        s = scene(f"Ending {number}", f"Ending {number}")
        s.do(wait(1.0), await_input("start", "a"))
        s.go("Title")
