# Ankara: a real saz, our darbuka

The saz is always a real performance; notes stitched together from samples were rejected by the creator every time. We only write the drum.

1. `ayir.py` takes a rhythm box or drum out of the recording and lifts the singer off it (own environment, torch + demucs).
2. `eslik.py` follows the player's beat and lays the darbuka under him. `darbuka.py` holds the strokes, the patterns and the arranging.

## What the recordings taught us

- The düm belongs on the player's low-string stroke; the 16th after it is the one he leaves empty. The loudest treble stroke is the
  off-beat. Checked against the rhythm boxes in two wedding recordings: every kick lands on our düm.
- The two boxes play `D.tkD.t.` and `D..kD.T.` in 2/4.
- Players have a feel of their own: one puts every beat 18-26 ms behind an even grid, all through the piece. `settle()` measures that and
  the darbuka plays with him. Without it a third of the strokes were more than 20 ms apart, with it an eighth, as in the approved v8.
- Phrases are not always eight bars. In "Bahçe Duvarından Aştım" a verse is 6 lines + 3 lines of chorus, 4 bars each; the instrumental is
  5+5+4 bars and starts one beat late, so the bar before it has three beats.

## Recipes

Both recordings are on YouTube under Creative Commons Attribution, which allows reuse with credit. Check the licence again before publishing,
and check the rights to the tune itself: the licence covers the performance only.
SymbTr lists "Bahçe Duvarını" under Neşet Ertaş, so the first one may need permission for the composition; Fidayda is listed as a folk tune of
Ankara without a composer.

| Track | Recording | Tempo map |
|---|---|---|
| Bahçe Duvarından Aştım | `Ggg8mAYGUFU`, İki Saz Arşiv, one man with a bağlama on the street | `0:.634,30:.622,70:.616,110:.61,150:.6,190:.597` |
| Hüdayda (Fidayda) | `nwPGjh6kmz0`, Mevlüt Kumkale, wedding hall, with a rhythm box | `0:0.632` |

```
# Bahçe, the whole song with the singer: --match .4 --ring 1.1
--form 8,0-11.4:saz:5+4,11.4-41.2:soz,41.2-56.5:nakarat,56.5-73.9:saz:5+5+4,73.9-103.4:soz,103.4-118.5:nakarat,118.5-135.7:saz:5+5+4,135.7-164.7:soz,164.7-179.6:nakarat,179.6-196.5:saz:5+5+4,196.5-206.1:soz,206.1-224:nakarat:4+4+4+3
# Bahçe, saz and darbuka only (the voice subtracted outside the instrumental parts, so no syllable leaks into a cut)
--form 8,0-11.4:saz:5+4,56.5-73.9:saz:5+5+4,6,118.5-135.7:saz:5+5+4,179.6-196.5:saz:5+5+4,220.4-224:saz:3
# Hüdayda, from the _clean.wav of ayir.py: --match .6 --ring .45
--form 6,0-15.6:soz:4+4+4,15.6-47.2:saz:4+4+4+4+4+5,47.2-59.8:soz:4+4+2,59.8-64.9:saz:4,64.9-75:soz:4+4,75-77.5:saz:2,39.6-47.2:saz:2+4
```

Credits to publish with: the recording's channel, title and licence as above, and "Darbuka: Doumbek by pjcohen, freesound.org, CC BY 4.0".
