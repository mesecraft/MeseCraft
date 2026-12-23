--MCmobs v0.4
--maikerumine
--made for MC like Survival game
--License for code WTFPL and otherwise stated in readmes
--###################
--################### PARROT
--###################
mobs:register_mob("mesecraft_mobs:parrot", {
	type = "animal",
	passive = true,
	hp_min = 6,
	hp_max = 6,
	collisionbox = {-0.25, -0.01, -0.25, 0.25, 0.89, 0.25},
	visual = "mesh",
	mesh = "mesecraft_mobs_parrot.b3d", -- built by utils/models/animals.py
	textures = {{"mesecraft_mobs_parrot_blue.png"},{"mesecraft_mobs_parrot_green.png"},{"mesecraft_mobs_parrot_grey.png"},{"mesecraft_mobs_parrot_red_blue.png"},{"mesecraft_mobs_parrot_yellow_blue.png"}},
	visual_size = {x = 0.8, y = 0.8},
	walk_velocity = 4,
	run_velocity = 6,
	drops = {
		{name = "mesecraft_mobs:chicken_feather",
		chance = 2,
		min = 0,
		max = 2,},
	},
	animation = {
		stand_start = 0, stand_end = 80, stand_speed = 50,
		walk_start = 90, walk_end = 130, walk_speed = 30,
		run_start = 140, run_end = 160, run_speed = 40,
	},
	water_damage = 0,
	lava_damage = 4,
	light_damage = 0,
	step_height = 0,
	fall_damage = 0,
	fall_speed = 0,
	attack_type = "dogfight",
	floats = 1,
	fly = true,
	view_range = 16,
	follow = { "farming:seed_wheat", "farming:seed_cotton" },
	on_rightclick = function(self, clicker)
		if self._doomed then return end
		local item = clicker:get_wielded_item()
		-- Feed to tame, but not breed
		if mobs:feed_tame(self, clicker, 1, false, true) then return end
		if mobs:protect(self, clicker) then return end
		if mobs:capture_mob(self, clicker, 0, 50, 80, false, nil) then return end
	end,

})

-- Spawn disabled because parrots are not very smart.
mobs:spawn_specific("mesecraft_mobs:parrot", {"default:dirt_with_rainforest_litter", "default:jungleleaves", "default:junglewood"}, {"air"}, 0, 15, 240, 4000, 4, 10, 120)

-- spawn eggs
mobs:register_egg("mesecraft_mobs:parrot", "Parrot", "wool_red.png", 1)
