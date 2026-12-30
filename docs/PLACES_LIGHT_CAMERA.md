# Places, light, weather and camera

## Places

`farm, garden, park, playground, street, beach, bus, bedroom, nursery, kitchen, bathroom, classroom, barn, fantasy, stage`

Each place is generated, so `{"seed": 5}` gives another arrangement of the same place and `{"season": "winter"}` another time of year (`summer, spring, autumn, blossom, winter, candy`). The area in front of the camera is always kept free for dancing. Leaves, grass, clouds, water, windmill, cars, surf, steam and soap bubbles move by themselves. Rooms have a ceiling that the camera sees but that keeps no light out.

Options of single places go into `set_opts`: `street` takes `"wet": true` (shining ground and puddles), `"rainbow": true` and `"cars": false`; `farm` takes `"sun": true` for a sun with a face.

**The bus** (`studio/environments/rides.py`) stands still around the middle of the stage while road, meadows, fences, trees and houses roll past, so movements, cameras and light work as everywhere else. Children stand at the open side (`"at": [-0.55, -0.34]`, x from −2.1 to 1.0); a grown-up drives at `"at": [1.66, 0.068], "facing": 78` with the movement `drive` or `honk`, and the steering wheel places itself between the hands of the driver, tall or small, and turns with them. Options: `"view": "country"` or `"town"`, `"speed": 2.6` (metres per second, 0 = waiting), `"bumps": [16, 17]` (beats on which it hops), and the colours `col, second, trim, roof`. A camera near `"yaw": 56` shows the face of the bus, one near 26 shows everybody from the side; around 40 the front post hides the driver.

**The barn** (`barn`) is a dance floor of warm boards with bales of hay, a wide gate to the evening fields and strings of lights; the coloured bulbs take turns on the beat. It brings its own light, `lantern`. `"party": false` takes the bunting and the coloured bulbs away.

`python -m studio list props` shows all building blocks. Any of them can stand in a shot, be held in a hand, or bounce to the beat:

```json
[{"prop": "ball", "at": [1.2, 0.3], "bounce": 0.3}, {"prop": "pumpkin", "hold": "leo", "side": "R", "start": 4, "end": 12}]
```

A held prop is carried upright in front of the body: things with a stem such as a flower go into the fist, everything else stands on the open hand. Large props are made smaller to fit; `scale` sets the size yourself. `"side": "both"` carries it with two hands, as wide as fits between the palms. Teddy, book, mixing bowl, umbrella, balloon, toothbrush, wand and lantern are made for holding; give the last five `"scale": 1`. With one hand the other arm keeps dancing. `"carry": false` leaves the holding arm to the movement as well. `start` and `end` say between which beats the prop is there.

**Weather:** rain, snow, leaves, petals, fireflies. `"box": [x0, x1, y0, y1]` limits where it falls: `[-8, 8, 0.9, 14]` keeps rain behind the children. Whatever still drifts between the camera and a face fades out on its own (`Scene.sight`, `fx.free`). **Bursts at a beat:** confetti, stars, hearts, notes, bubbles, and `splash`, a crown of water with rings where a foot lands.

## Light

`morning, noon, golden, sunset, overcast, night, dream, indoor_day, indoor_night, lantern, studio`

Characters have their own soft key, rim and fill light that follow them, so faces stay readable in every place. At night street lamps, house windows and stars switch on. Single values can be changed in a shot: `"light_opts": {"exposure": 0.2, "key": 40}`.

Colour management is Khronos PBR Neutral: colours arrive on screen as they were designed.

## Camera

```json
{"size": "medium", "move": "orbit_left", "amount": 0.8, "yaw": -12, "height": "low", "on": ["mimi"]}
```

| Option | Values |
|---|---|
| `size` | extreme_close, close, medium_close, medium, cowboy, full, wide, establishing |
| `move` | static, push, pull, truck_left, truck_right, pan_left, pan_right, orbit_left, orbit_right, crane_up, crane_down, reveal, whip_in, bounce |
| `amount` | strength of the move, 1 is normal |
| `yaw`, `height` | angle around the cast; worm, low, eye, high, very_high, top or degrees |
| `on` | whom to frame; without it everybody |
| `offset` | moves the cast in the picture, (right, up) as a share of the frame |
| `lens`, `fstop`, `handheld` | millimetres, depth of field, slight shake. Without `fstop` the depth of field is chosen so that every face in the shot is sharp and the background soft |
| `follow` | how closely the camera follows walking people |

The size is reached by itself for any number and height of people, and the picture never cuts through a neighbour. The camera stays above the ground. Meadow flowers that would stand between the camera and a face are left out of that shot automatically.

Contact sheet of all lights, seasons and weather: [images/looks.jpg](images/looks.jpg).
