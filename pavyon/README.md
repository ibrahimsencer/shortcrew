# Pavyon Card

Parody bank ad. `card.html` is the 3D card (three.js; two-way sequins, `?flip=0..1`, `?bare=1`, `rx ry rz s x y`),
`kemal.html` the interview still. `npm i`, then `NODE_PATH=$(npm root -g) node shot.mjs card.html out.png`.
Voice: Chatterbox Multilingual (MIT) in Turkish, on the CPU.
`clip.mjs page out.mp4 seconds [voice.wav]` renders `window.frame(t, mouth)`; the mouth follows the voice file.
Voices: the bank is the model's own voice (`0.6|0.3|0.6||`); Kemal is the same voice slowed to 0.84 and used as the reference (`0.3|0.4|0.7|kref.wav|`).
