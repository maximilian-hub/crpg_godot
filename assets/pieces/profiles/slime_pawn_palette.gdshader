shader_type canvas_item;

uniform vec4 shadow_color : source_color = vec4(0.035, 0.18, 0.055, 1.0);
uniform vec4 highlight_color : source_color = vec4(0.32, 0.90, 0.28, 1.0);

void fragment() {
	vec4 source = texture(TEXTURE, UV);
	bool preserved_outline = all(lessThan(source.rgb, vec3(0.5 / 255.0)));
	if (preserved_outline) {
		COLOR = vec4(vec3(0.0), source.a);
	} else {
		float luminance = dot(source.rgb, vec3(0.299, 0.587, 0.114));
		float palette_position = smoothstep(0.015, 0.34, luminance);
		COLOR = vec4(mix(shadow_color.rgb, highlight_color.rgb, palette_position), source.a);
	}
}
