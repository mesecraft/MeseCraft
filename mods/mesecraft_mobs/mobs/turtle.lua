--###################
--################### TURTLE
--###################
-- drops seagrass
-- TODO, drops, attributions, swim & land walk, coral&sea spawning.
mobs:register_mob("mesecraft_mobs:turtle", {
	type = "animal",
	passive = true,
	runaway = true,
	stepheight = 1.2,
	hp_min = 30,
	hp_max = 30,
	armor = 100,
	collisionbox = {-0.35, -0.01, -0.35, 0.35, 1, 0.35},
	visual = "mesh",
	mesh = "mesecraft_mobs_turtle.b3d", -- built by utils/models/animals.py
	textures = {
		{"mesecraft_mobs_turtle.png"},
	},
	visual_size = {x = 1, y = 1},
	walk_velocity = 0.6,
	run_velocity = 2,
	jump = false,
	fly = true,
	fly_in = "default:water_source",
	animation = {
		stand_start = 0, stand_end = 80, stand_speed = 20,
		walk_start = 90, walk_end = 130, walk_speed = 20,
		run_start = 140, run_end = 160, run_speed = 40,
		fly_start = 90, fly_end = 130, fly_speed = 20,
	},
})
-- Register spawning parameters.
mobs:spawn_specific("mesecraft_mobs:turtle", {"default:coral_brown", "default:coral_orange","default:coral_cyan","default:coral_green","default:coral_pink", "decorations_sea:seagrass_02", "decorations_sea:seagrass_03", "decorations_sea:seagrass_05", "decorations_sea:seagrass_06", "decorations_sea:coral_plantlike_01", "decorations_sea:coral_plantlike_02", "decorations_sea:coral_plantlike_03", "decorations_sea:coral_plantlike_04", "decorations_sea:coral_plantlike_05"}, {"default:water_flowing","default:water_source", "default:sand"}, 7, 16, 120, 120, 6, -100, -2)

-- Register spawn egg.
mobs:register_egg("mesecraft_mobs:turtle", "Turtle Spawn Egg", "default_water.png", 1)
