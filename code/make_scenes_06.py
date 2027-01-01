"""실험 6의 새 장면 100개를 만든다. 옷 50가지와 장소 50곳은 두 번씩, 자세 25가지는 네 번씩 쓴다. 같은 옷과 장소의 짝은 되풀이하지 않는다."""
import csv,hashlib,json,os,random,sys
sys.path.insert(0,'code');import lab
OUTFIT='''a cream cable-knit sweater, slim blue jeans and white sneakers
a beige trench coat worn open over a white blouse, black trousers and brown loafers
a red checked flannel shirt over a white T-shirt, dark jeans and brown hiking boots
a gray hooded sweatshirt, black jogger pants and gray running shoes
a navy blazer, a light blue shirt, gray slacks and black flat shoes
a mustard yellow cardigan, a white T-shirt, olive chinos and canvas shoes
a black leather jacket, a white T-shirt, black jeans and black ankle boots
a green apron over a white shirt, dark jeans and black work shoes
a yellow raincoat, navy leggings and yellow rubber boots
a white lab coat over a lavender blouse, gray trousers and white sneakers
a denim jacket, a striped T-shirt, white trousers and blue sneakers
a short-sleeved linen shirt, khaki shorts and brown sandals
a burgundy turtleneck, a gray plaid wool skirt to the knee, black tights and black boots
a white chef jacket, black trousers and black kitchen shoes
a teal windbreaker, black running tights and orange running shoes
a light gray pantsuit, a white silk blouse and silver flat shoes
a brown corduroy jacket, a cream sweater, navy trousers and brown boots
a pale pink sweatshirt, light gray sweatpants and white slippers
a black T-shirt, paint-stained blue overalls and white sneakers
a dark green parka, a gray sweater, black trousers and snow boots
a sky blue knee-length shirt dress with a belt, and white flat shoes
a white karate uniform with a black belt, and bare feet
a red puffer vest, a navy sweater, jeans and tan boots
a purple cardigan, a white blouse, black trousers and black loafers
an orange T-shirt, a brown utility vest, cargo pants and work boots
a black turtleneck, a camel wool coat worn open, gray trousers and black ankle boots
a white polo shirt, navy shorts and white tennis shoes
a floral knee-length summer dress and beige sandals
a silver bomber jacket, a black T-shirt, gray cargo pants and white high-top sneakers
a gray knitted vest over a white shirt, brown trousers and brown loafers
a mint green hoodie, white shorts and mint sneakers
a navy mechanic jumpsuit with rolled sleeves and black boots
a white blouse, high-waisted brown trousers with suspenders, and brown oxford shoes
a striped long-sleeved shirt, a denim skirt to the knee and red sneakers
a blue baseball jacket, a white T-shirt, gray jeans and blue sneakers
a cream fleece jacket, green hiking pants and brown hiking shoes
a black waistcoat, a white shirt, black trousers and black polished shoes
a coral blouse, white wide-cropped trousers and tan sandals
a dark red sweater, black jeans and gray sneakers
a light brown suede jacket, a white T-shirt, blue jeans and cowboy boots
a navy peacoat, a gray scarf, dark trousers and black boots
a yellow T-shirt, denim overalls and yellow sneakers
a lavender tracksuit with white stripes and white sneakers
a white linen shirt, a brown leather apron, gray trousers and brown boots
a turquoise short-sleeved shirt, beige shorts and blue sandals
a charcoal wool dress to the knee, black tights and black flat shoes
a pink raincoat, gray trousers and gray rubber boots
a green plaid jacket, a black turtleneck, beige trousers and brown boots
a blue work shirt, black trousers and a tool belt, with brown work boots
a white sweatshirt, black wide-cropped pants and black sneakers'''.split('\n')
PLACE='''a quiet park path lined with maple trees
a bright loft studio with wooden floorboards
a stone bridge over a small river
a greenhouse full of ferns
a wide sandy beach at low tide
a cozy library aisle with tall bookshelves
a rooftop garden with potted herbs
a snowy village lane
a train platform with an empty track
a flower market with buckets of tulips
a modern kitchen with a tiled floor
a mountain trail above the clouds
a covered arcade with round lamps
a pottery workshop with clay vases on shelves
a lakeside wooden pier
a museum hall with marble statues
a lavender field
a small bicycle repair shop
a harbor with moored fishing boats
a bamboo grove with a gravel path
a dance studio with a large mirror on the side wall
a desert road with distant red cliffs
a farmyard with hay bales
a hotel lobby with a patterned carpet
a rainy street with puddles
a terrace overlooking terraced rice fields
a music room with a grand piano
an aquarium corridor with blue light
a courtyard with a stone fountain
a cherry orchard in bloom
a hangar with a small propeller plane
a wooden cabin porch
a tennis court
a spiral staircase hall with a checkered floor
a windy hill with white wind turbines
a bakery with baskets of bread
a planetarium foyer with a hanging model of planets
a pine forest clearing
a plain light gray photo studio backdrop
a sunny balcony with a tiled floor
an autumn vineyard
a canal street with brick houses
a sculpture garden with trimmed hedges
a ski lodge lounge with a fireplace
a wide plaza with pigeons
a carpentry workshop with wooden planks
a lighthouse walkway by the sea
a tea garden with a wooden gate
a skate park with smooth concrete ramps
an observatory deck at dusk'''.split('\n')
POSE='''stands facing the camera with both arms relaxed at her sides
stands with one hand on her hip and the other arm relaxed
walks toward the camera with a light step
stands with both hands in her pockets
stands with her arms crossed in front of her chest
waves with her raised right hand
holds a paper bag in front of her with both hands
stands with her hands clasped behind her back
stretches one arm straight up above her head
carries a small wooden box with both hands at waist height
turns slightly to the left and looks at the camera
turns slightly to the right and looks at the camera
stands with her feet apart and both hands on her hips
points to the side with her left arm extended
holds a closed umbrella at her side
leans her weight on one leg and tilts her head slightly
holds a mug in both hands at chest height
opens both arms wide to the sides
holds a folded blanket against her chest
steps forward with her left foot and swings her arms
touches her chin with one hand in thought
holds the strap of a shoulder bag with one hand
gives a thumbs-up with her right hand
stands straight with her hands folded in front of her
holds a bouquet of flowers in one hand at her side'''.split('\n')
LIGHT=['soft morning light','clear midday light','warm late afternoon light','even cloudy daylight','gentle indoor lamp light']
FACE=['a calm smile','a bright open smile','a serious look','a curious look','a relaxed neutral expression']
R=random.Random(20270101);mix=lambda a:R.sample(list(a),len(a));A,B=range(25),range(25,50);Q=[]
for c,o,p in(('haru',A,A),('sia',B,B),('moa',A,B),('teacher',B,A)):
    for i,(x,y,z) in enumerate(zip(mix(o),mix(p),mix(A)),1):
        k=f'h{len(Q)+1:03d}_{c}'
        t=(f"The woman from Picture 1 is {lab.LOOK[c]}. Full-body view at eye level. Her whole body is visible from the top of her head to her feet, with clear space above her head and below her shoes, and she stands upright in the center of the vertical frame. "
           f"She {POSE[z]}. She wears {OUTFIT[x]}. Her face shows {R.choice(FACE)}. The setting is {PLACE[y]}, in {R.choice(LIGHT)}. Only one person is in the picture. Clean anime illustration with fine line art and soft shading. No text, letters or logos.")
        Q.append(dict(id=k,who=c,outfit=x,place=y,pose=z,prompt=t,seed=int(hashlib.sha256(k.encode()).hexdigest()[:8],16)%2**31,wh=[832,1248]))
assert len(Q)==100 and len({(q['outfit'],q['place']) for q in Q})==100 and len({q['prompt'] for q in Q})==100 and len({q['seed'] for q in Q})==100
old={json.loads(l)['seed'] for l in open('prompts/prompts.jsonl',encoding='utf-8')};assert not old&{q['seed'] for q in Q}
json.dump(Q,open('data/scenes_06.json','w',encoding='utf-8'),ensure_ascii=False,indent=1);print(len(Q),Q[0]['prompt'],[sum(len(q['prompt'].split())==n for q in Q) and n for n in(min(len(q['prompt'].split()) for q in Q),max(len(q['prompt'].split()) for q in Q))])
