extends RefCounted
class_name CheckerDisc

const WIDTH := 96
const CROWN := [Vector2(-19, -12), Vector2(-9, -5), Vector2(0, -17),
	Vector2(9, -5), Vector2(19, -12), Vector2(14, 10), Vector2(-14, 10)]
static var textures := {}

static func texture(color: String, crowned: bool) -> Texture2D:
	var key := color + str(crowned)
	if textures.has(key): return textures[key]
	var image := Image.create(WIDTH, WIDTH + 32, false, Image.FORMAT_RGBA8)
	var face := Color("#b3302e") if color == "white" else Color("#353638")
	var rim := Color("#f19575") if color == "white" else Color("#999998")
	for layer in range(2 if crowned else 1):
		var center := Vector2(47.5, 63.5 - layer * 18)
		for y in range(image.get_height()):
			for x in range(WIDTH):
				var point := Vector2(x, y) - center
				var radius := point.length()
				if radius < 46:
					var paint := face
					if radius > 43 or absf(radius - 34) < 1.5: paint = rim
					if layer == 1 and radius < 24 and Geometry2D.is_point_in_polygon(point, CROWN):
						paint = rim
					image.set_pixel(x, y, paint)
				elif point.y > 0 and (point - Vector2(0, 11)).length() < 46:
					image.set_pixel(x, y, face.darkened(0.45))
	var result := ImageTexture.create_from_image(image)
	textures[key] = result
	return result
