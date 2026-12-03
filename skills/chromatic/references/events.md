# GB Studio 4.3.2 events

Every event GB Studio's script compiler accepts, with its argument names and
defaults, generated from GB Studio's own definitions. Build any of them with
`gbs.ev("EVENT_NAME", arg=value, ...)`; nested scripts go in the second
positional argument, e.g. `ev("EVENT_LOOP", {"true": [...]})`.

Conventions:

- Arguments whose default looks like `{"type":"number","value":0}` are script
  values: wrap them with `gbs.val(...)` (ints, bools, `Var`s) or build
  expressions with `eq`, `gt`, `add`, `and_`, and so on.
- Arguments defaulting to `"LAST_VARIABLE"` take a variable id: pass `var.id`.
- `actorId` takes an actor id, `"player"`, or `"$self$"` (the actor whose
  script is running). `sceneId` takes a scene id. `spriteSheetId`, `musicId`
  and the like take the `id` from that asset's `.gbsres` file.
- `children` names the nested script slots the event has.
- The common ones already have helpers in `gbs.py` (`text`, `if_`, `set_var`,
  `switch_scene`, `actor_set_frame`, ...); prefer those.

## ACTOR

- **EVENT_ACTOR_ACTIVATE** `actorId`="$self$"
- **EVENT_ACTOR_COLLISIONS_DISABLE** `actorId`="$self$"
- **EVENT_ACTOR_COLLISIONS_ENABLE** `actorId`="$self$"
- **EVENT_ACTOR_DEACTIVATE** `actorId`="$self$"
- **EVENT_ACTOR_EFFECTS** `effect`="flicker" (flicker/splitIn/splitOut), `actorId`="$self$", `distance`=20, `speed`=2, `time`=0.5, `frames`=30
- **EVENT_ACTOR_EMOTE** `actorId`="$self$", `emoteId`="LAST_EMOTE"
- **EVENT_ACTOR_GET_DIRECTION** `actorId`="$self$", `direction`="LAST_VARIABLE"
- **EVENT_ACTOR_GET_POSITION** `actorId`="$self$", `vectorX`="LAST_VARIABLE", `vectorY`="LAST_VARIABLE"
- **EVENT_ACTOR_HIDE** `actorId`="$self$"
- **EVENT_ACTOR_INVOKE** `actorId`="$self$"
- **EVENT_ACTOR_MOVE_CANCEL** `actorId`="$self$"
- **EVENT_ACTOR_MOVE_RELATIVE** `actorId`="$self$", `x`={"type":"number","value":0}, `y`={"type":"number","value":0}, `collideWith`=["walls"] (walls/actors), `lockDirection`=[] (x/y), `moveType`="horizontal"
- **EVENT_ACTOR_MOVE_TO** `actorId`="$self$", `x`={"type":"number","value":0}, `y`={"type":"number","value":0}, `collideWith`=["walls"] (walls/actors), `lockDirection`=[] (x/y), `moveType`="horizontal"
- **EVENT_ACTOR_MOVE_TO_VALUE** `actorId`="$self$", `vectorX`="LAST_VARIABLE", `vectorY`="LAST_VARIABLE"
- **EVENT_ACTOR_PUSH** `continue`=false
- **EVENT_ACTOR_SET_ANIMATE** `actorId`="$self$", `animate`=true
- **EVENT_ACTOR_SET_ANIMATION_SPEED** `actorId`="$self$", `speed`=15
- **EVENT_ACTOR_SET_COLLISION_BOX** `actorId`="$self$", `x`={"type":"number","value":0}, `y`={"type":"number","value":-8}, `width`={"type":"number","value":16}, `height`={"type":"number","value":16}
- **EVENT_ACTOR_SET_DIRECTION** `actorId`="$self$", `direction`={"type":"direction","value":"up"}
- **EVENT_ACTOR_SET_FRAME** `actorId`="$self$", `frame`={"type":"number","value":0}
- **EVENT_ACTOR_SET_FRAME_TO_VALUE** `actorId`="$self$", `variable`="LAST_VARIABLE"
- **EVENT_ACTOR_SET_MOVEMENT_SPEED** `actorId`="$self$", `speed`=1
- **EVENT_ACTOR_SET_POSITION** `actorId`="$self$", `x`={"type":"number","value":0}, `y`={"type":"number","value":0}
- **EVENT_ACTOR_SET_POSITION_RELATIVE** `actorId`="$self$", `x`={"type":"number","value":0}, `y`={"type":"number","value":0}
- **EVENT_ACTOR_SET_POSITION_TO_VALUE** `actorId`="$self$", `vectorX`="LAST_VARIABLE", `vectorY`="LAST_VARIABLE"
- **EVENT_ACTOR_SET_SPRITE** `actorId`="$self$", `spriteSheetId`="LAST_SPRITE"
- **EVENT_ACTOR_SET_STATE** `actorId`="$self$", `spriteStateId`="", `loopAnim`=true
- **EVENT_ACTOR_SHOW** `actorId`="$self$"
- **EVENT_ACTOR_START_UPDATE** `actorId`="$self$"
- **EVENT_ACTOR_STOP_UPDATE** `actorId`="$self$"
- **EVENT_LAUNCH_PROJECTILE** `spriteSheetId`="LAST_SPRITE", `spriteStateId`="", `actorId`="$self$", `x`=0, `y`=0, `directionType`="direction" (direction/actor/target/angle/anglevar), `otherActorId`="$self$", `direction`="right", `angle`=0, `angleVariable`="LAST_VARIABLE", `targetActorId`="$self$", `speed`=2, `animSpeed`=15, `lifeTime`=1, `initialOffset`=0, `loopAnim`=true, `destroyOnHit`=true, `collisionGroup`="3", `collisionMask`=["1"]
- **EVENT_LAUNCH_PROJECTILE_SLOT** `actorId`="$self$", `x`=0, `y`=0, `directionType`="direction" (direction/actor/target/angle/anglevar), `otherActorId`="$self$", `direction`="right", `angle`=0, `angleVariable`="LAST_VARIABLE", `targetActorId`="$self$", `slot`=0 (0/1/2/3/4)
- **EVENT_LOAD_PROJECTILE_SLOT** `slot`=0 (0/1/2/3/4), `spriteSheetId`="LAST_SPRITE", `spriteStateId`="", `speed`=2, `animSpeed`=15, `lifeTime`=1, `initialOffset`=0, `loopAnim`=true, `destroyOnHit`=true, `collisionGroup`="3", `collisionMask`=["1"]
- **EVENT_PLAYER_BOUNCE** `height`="medium" (low/medium/high)
- **EVENT_PLAYER_SET_SPRITE** `spriteSheetId`="LAST_SPRITE"
- **EVENT_HIDE_SPRITES** 
- **EVENT_SHOW_SPRITES** 
- **EVENT_WEAPON_ATTACK** `spriteSheetId`="LAST_SPRITE", `actorId`="$self$", `offset`=10, `collisionGroup`="3", `collisionMask`=["1"]

## CAMERA

- **EVENT_CAMERA_LOCK** `speed`=1, `axis`=["x","y"] (x/y), `preventScroll`
- **EVENT_CAMERA_MOVE_TO** `x`={"type":"number","value":0}, `y`={"type":"number","value":0}, `speed`=1
- **EVENT_CAMERA_PROPERTY_SET** `property`="camera_deadzone_x" (camera_deadzone_x/camera_deadzone_y/camera_offset_x/camera_offset_y), `value`={"type":"number","value":0}
- **EVENT_CAMERA_SET_BOUNDS** `x`={"type":"number","value":0}, `y`={"type":"number","value":0}, `width`={"type":"number","value":20}, `height`={"type":"number","value":18}
- **EVENT_CAMERA_SET_LOCK** `axis`=["x","y"] (x/y), `preventScroll`
- **EVENT_CAMERA_SET_POSITION** `x`={"type":"number","value":0}, `y`={"type":"number","value":0}
- **EVENT_CAMERA_SHAKE** `time`=0.5, `frames`=30, `shakeDirection`="horizontal", `magnitude`={"type":"number","value":5}

## COLOR

- **EVENT_PALETTE_SET_BACKGROUND** `palette0`="keep", `palette1`="keep", `palette2`="keep", `palette3`="keep", `palette4`="keep", `palette5`="keep", `palette6`="keep", `palette7`="keep"
- **EVENT_PALETTE_SET_EMOTE** `palette`=""
- **EVENT_PALETTE_SET_SGB** `palette1`="keep", `palette2`="keep", `palette3`="keep", `palette4`="keep"
- **EVENT_PALETTE_SET_SPRITE** `palette0`="keep", `palette1`="keep", `palette2`="keep", `palette3`="keep", `palette4`="keep", `palette5`="keep", `palette6`="keep", `palette7`="keep"
- **EVENT_PALETTE_SET_UI** `palette`=""
- **EVENT_SET_SGB_COLOR_AREA** `x`=0, `y`=0, `width`=4, `height`=4, `fill`="none" (none/0/1/2/3), `border`="none" (none/0/1/2/3), `outside`="none" (none/0/1/2/3)

## CONTROL_FLOW

- **EVENT_CALL_CUSTOM_EVENT** `customEventId`
- **EVENT_IF** `condition`={"type":"eq","valueA":{"type":"variable","value":"LAST_VARIABLE"},"valueB":{"type":"number","value":1}} — children: `true`, `false`
- **EVENT_IF_ACTOR_AT_POSITION** `actorId`="$self$", `x`={"type":"number","value":0}, `y`={"type":"number","value":0} — children: `true`, `false`
- **EVENT_IF_ACTOR_DIRECTION** `actorId`="$self$", `direction`={"type":"direction","value":"up"} — children: `true`, `false`
- **EVENT_IF_ACTOR_DISTANCE_FROM_ACTOR** `actorId`="player", `operator`="<=", `distance`={"type":"number","value":0}, `otherActorId`="$self$" — children: `true`, `false`
- **EVENT_IF_ACTOR_RELATIVE_TO_ACTOR** `actorId`="player", `operation`="up" (up/down/left/right), `otherActorId`="$self$" — children: `true`, `false`
- **EVENT_IF_COLOR_SUPPORTED**  — children: `true`, `false`
- **EVENT_IF_CURRENT_SCENE_IS** `sceneId`="LAST_SCENE" — children: `true`, `false`
- **EVENT_IF_DEVICE_GBA**  — children: `true`, `false`
- **EVENT_IF_DEVICE_SGB**  — children: `true`, `false`
- **EVENT_IF_FALSE** `variable`="LAST_VARIABLE" — children: `true`, `false`
- **EVENT_IF_FLAGS_COMPARE** `variable`="LAST_VARIABLE", `flag`=0 — children: `true`, `false`
- **EVENT_IF_TRUE** `variable`="LAST_VARIABLE" — children: `true`, `false`
- **EVENT_LOOP**  — children: `true`
- **EVENT_LOOP_FOR** `variable`="LAST_VARIABLE", `from`={"type":"number","value":0}, `comparison`="<=", `to`={"type":"number","value":10}, `operation`="+=", `value`={"type":"number","value":1} — children: `true`
- **EVENT_LOOP_WHILE** `condition`={"type":"lt","valueA":{"type":"variable","value":"LAST_VARIABLE"},"valueB":{"type":"number","value":10}} — children: `true`
- **EVENT_SCENE_UPDATE_PAUSE** 
- **EVENT_SCENE_UPDATE_RESUME** 
- **EVENT_SCRIPT_LOCK** 
- **EVENT_STOP** 
- **EVENT_SCRIPT_UNLOCK** 
- **EVENT_SWITCH** `variable`="LAST_VARIABLE", `choices`=2, `value0`={"type":"number","value":1}, `value1`={"type":"number","value":2}, `value2`={"type":"number","value":3}, `value3`={"type":"number","value":4}, `value4`={"type":"number","value":5}, `value5`={"type":"number","value":6}, `value6`={"type":"number","value":7}, `value7`={"type":"number","value":8}, `value8`={"type":"number","value":9}, `value9`={"type":"number","value":10} — children: `true0`, `true1`, `true2`, `true3`, `true4`, `true5`, `true6`, `true7`, `true8`, `true9`, `true10`, `true11`, `true12`, `true13`, `true14`, `true15`, `false`
- **EVENT_THREAD_START** `variable`="T0" — children: `true`
- **EVENT_THREAD_STOP** `variable`="T0"

## DIALOGUE

- **EVENT_MENU** `variable`="LAST_VARIABLE", `items`=2, `option1`="", `option2`="", `option3`="", `option4`="", `option5`="", `option6`="", `option7`="", `option8`="", `cancelOnLastOption`, `cancelOnB`=true, `layout`="dialogue" (dialogue/menu)
- **EVENT_SET_DIALOGUE_FRAME** `tilesetId`
- **EVENT_SET_FONT** `fontId`="LAST_FONT"
- **EVENT_CHOICE** `variable`="LAST_VARIABLE", `trueText`="", `falseText`=""
- **EVENT_DIALOGUE_CLOSE_NONMODAL** `speed`=-3
- **EVENT_TEXT** `text`="", `avatarId`="", `minHeight`=4, `maxHeight`=7, `textX`=1, `textY`=1, `textHeight`=5, `position`="bottom" (bottom/top), `clearPrevious`=true, `showFrame`="true", `speedIn`=-1, `speedOut`=-1, `closeWhen`="key" (key/text/notModal), `closeButton`="a" (a/b/any), `closeDelayTime`=0.5, `closeDelayFrames`=30
- **EVENT_TEXT_DRAW** `text`="", `x`=1, `y`=1, `location`="background" (background/overlay)
- **EVENT_TEXT_SET_ANIMATION_SPEED** `speedIn`=0, `speedOut`=0, `speed`=1, `allowFastForward`=true
- **EVENT_TEXT_SET_SOUND_EFFECT** `type`="tone", `pitch`=4, `frequency`=300, `duration`=0.05, `effect`=0

## ENGINE_FIELDS

- **EVENT_REMOVE_ADVENTURE_CALLBACK_SCRIPT** `event`="groundStart" (groundStart/groundEnd/dashStart/dashReady/dashEnd/knockbackStart/knockbackEnd/blankStart/blankEnd/runStart/runEnd/pushStart/pushEnd)
- **EVENT_SET_ADVENTURE_CALLBACK_SCRIPT** `event`="groundStart" (groundStart/groundEnd/dashStart/dashReady/dashEnd/knockbackStart/knockbackEnd/blankStart/blankEnd/runStart/runEnd/pushStart/pushEnd) — children: `script`
- **EVENT_ADVENTURE_STATE_SET** `state`="ground" (ground/dash/knockback/blank/run/push)
- **EVENT_ENGINE_FIELD_SET** `engineFieldKey`="LAST_ENGINE_FIELD", `value`={"type":"number","value":0}
- **EVENT_ENGINE_FIELD_STORE** `engineFieldKey`="LAST_ENGINE_FIELD", `value`="LAST_VARIABLE"
- **EVENT_REMOVE_PLATFORMER_CALLBACK_SCRIPT** `event`="fallStart" (fallStart/fallEnd/groundStart/groundEnd/jumpStart/jumpEnd/dashStart/dashReady/dashEnd/ladderStart/ladderEnd/wallStart/wallEnd/knockbackStart/knockbackEnd/blankStart/blankEnd/runStart/runEnd/floatStart/floatEnd)
- **EVENT_SET_PLATFORMER_CALLBACK_SCRIPT** `event`="fallStart" (fallStart/fallEnd/groundStart/groundEnd/jumpStart/jumpEnd/dashStart/dashReady/dashEnd/ladderStart/ladderEnd/wallStart/wallEnd/knockbackStart/knockbackEnd/blankStart/blankEnd/runStart/runEnd/floatStart/floatEnd) — children: `script`
- **EVENT_PLATFORMER_STATE_SET** `state`="fall" (fall/ground/jump/dash/ladder/wall/knockback/blank/run/float)

## INPUT

- **EVENT_IF_INPUT** `input`=["a","b"] — children: `true`, `false`
- **EVENT_AWAIT_INPUT** `input`=["a","b"]
- **EVENT_REMOVE_INPUT_SCRIPT** `input`=["b"]
- **EVENT_SET_INPUT_SCRIPT** `input`=["b"], `override`=true — children: `true`

## MATH

- **EVENT_IF_EXPRESSION** `expression`="" — children: `true`, `false`
- **EVENT_RNG_SEED** 
- **EVENT_VARIABLE_MATH** `vectorX`="LAST_VARIABLE", `operation`="set" (set/add/sub/mul/div/mod), `other`="true" (true/false/var/val/rnd), `vectorY`="LAST_VARIABLE", `value`="0", `minValue`="0", `maxValue`="32767", `clamp`=false
- **EVENT_VARIABLE_MATH_EVALUATE** `variable`="LAST_VARIABLE", `expression`=""

## MISC

- **EVENT_COMMENT** `text`=""
- **EVENT_GBVM_SCRIPT** `script`, `references`
- **EVENT_GROUP**  — children: `true`

## MUSIC

- **EVENT_MUSIC_PLAY** `musicId`="LAST_MUSIC"
- **EVENT_SET_MUSIC_ROUTINE** `routine`=0 — children: `true`
- **EVENT_MUSIC_STOP** 
- **EVENT_MUTE_CHANNEL** `channels` (0/1/2/3)
- **EVENT_SOUND_PLAY_EFFECT** `type`="beep", `priority`="medium" (low/medium/high), `pitch`=4, `frequency`=200, `duration`=0.5, `wait`=true, `effect`=0

## OTHER

- **EVENT_DEFINE_LABEL** `label`
- **EVENT_GOTO_LABEL** `label`
- **EVENT_LINK_CLOSE** 
- **EVENT_LINK_JOIN** 
- **EVENT_LINK_HOST** 
- **EVENT_LINK_TRANSFER** `sendVariable`="LAST_VARIABLE", `receiveVariable`="LAST_VARIABLE", `size`=1
- **EVENT_PRINT** `source`="background" (background/overlay), `margin`=2, `y`=0, `height`=18 — children: `true`, `false`

## SAVE_DATA

- **EVENT_CLEAR_DATA** `saveSlot`=0 (0/1/2)
- **EVENT_LOAD_DATA** `saveSlot`=0 (0/1/2)
- **EVENT_PEEK_DATA** `variableDest`="LAST_VARIABLE", `variableSource`="LAST_VARIABLE", `saveSlot`=0 (0/1/2)
- **EVENT_SAVE_DATA** `saveSlot`=0 (0/1/2) — children: `true`, `load`
- **EVENT_IF_SAVED_DATA** `saveSlot`=0 (0/1/2) — children: `true`, `false`

## SCENE

- **EVENT_REPLACE_TILE_XY** `x`={"type":"number","value":0}, `y`={"type":"number","value":0}, `tilesetId`="LAST_TILESET", `tileIndex`={"type":"number","value":0}
- **EVENT_REPLACE_TILE_XY_SEQUENCE** `x`={"type":"number","value":0}, `y`={"type":"number","value":0}, `tilesetId`="LAST_TILESET", `tileIndex`={"type":"number","value":0}, `frames`={"type":"number","value":1}, `variable`="LAST_VARIABLE"
- **EVENT_SCENE_POP_ALL_STATE** `fadeSpeed`="2"
- **EVENT_SCENE_POP_STATE** `fadeSpeed`="2"
- **EVENT_SCENE_PUSH_STATE** 
- **EVENT_SCENE_RESET_STATE** 
- **EVENT_SWITCH_SCENE** `sceneId`="LAST_SCENE", `x`={"type":"number","value":0}, `y`={"type":"number","value":0}, `direction`="", `fadeSpeed`="2"

## SCREEN

- **EVENT_FADE_IN** `speed`="2"
- **EVENT_FADE_OUT** `speed`="2"
- **EVENT_OVERLAY_HIDE** 
- **EVENT_OVERLAY_MOVE_TO** `x`=0, `y`=0, `speed`=-3
- **EVENT_OVERLAY_SET_SCANLINE_CUTOFF** `y`={"type":"number","value":150}
- **EVENT_OVERLAY_SHOW** `color`="black", `x`=0, `y`=0

## TIMER

- **EVENT_IDLE** 
- **EVENT_RATE_LIMIT** `variable`="LAST_VARIABLE", `time`={"type":"number","value":0.5}, `frames`={"type":"number","value":1} — children: `true`
- **EVENT_TIMER_DISABLE** `timer`=1 (1/2/3/4)
- **EVENT_TIMER_RESTART** `timer`=1 (1/2/3/4)
- **EVENT_SET_TIMER_SCRIPT** `timer`=1 (1/2/3/4), `duration`=0.5, `frames`=30 — children: `script`
- **EVENT_WAIT** `time`={"type":"number","value":0.5}, `frames`={"type":"number","value":1}

## VARIABLES

- **EVENT_DATA_TABLE** `indexVariable`="LAST_VARIABLE", `data`=[{"variable":"0","values":[{"type":"number","value":0}]}]
- **EVENT_IF_VALUE_COMPARE** `vectorX`="LAST_VARIABLE", `operator`="==", `vectorY`="LAST_VARIABLE" — children: `true`, `false`
- **EVENT_IF_VALUE** `variable`="LAST_VARIABLE", `operator`="==", `comparator`="0" — children: `true`, `false`
- **EVENT_ADD_FLAGS** `variable`="LAST_VARIABLE", `flag1`=false, `flag2`=false, `flag3`=false, `flag4`=false, `flag5`=false, `flag6`=false, `flag7`=false, `flag8`=false, `flag9`=false, `flag10`=false, `flag11`=false, `flag12`=false, `flag13`=false, `flag14`=false, `flag15`=false, `flag16`=false
- **EVENT_CLEAR_FLAGS** `variable`="LAST_VARIABLE", `flag1`=false, `flag2`=false, `flag3`=false, `flag4`=false, `flag5`=false, `flag6`=false, `flag7`=false, `flag8`=false, `flag9`=false, `flag10`=false, `flag11`=false, `flag12`=false, `flag13`=false, `flag14`=false, `flag15`=false, `flag16`=false
- **EVENT_DEC_VALUE** `variable`="LAST_VARIABLE"
- **EVENT_INC_VALUE** `variable`="LAST_VARIABLE"
- **EVENT_SET_FLAGS** `variable`="LAST_VARIABLE", `flag1`=false, `flag2`=false, `flag3`=false, `flag4`=false, `flag5`=false, `flag6`=false, `flag7`=false, `flag8`=false, `flag9`=false, `flag10`=false, `flag11`=false, `flag12`=false, `flag13`=false, `flag14`=false, `flag15`=false, `flag16`=false
- **EVENT_SET_FALSE** `variable`="LAST_VARIABLE"
- **EVENT_SET_TRUE** `variable`="LAST_VARIABLE"
- **EVENT_SET_VALUE** `variable`="LAST_VARIABLE", `value`={"type":"number","value":0}
- **EVENT_RESET_VARIABLES** 
