"""Actions of the robot, registered with the integration: known even while the robot is unreachable."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.components.camera import DOMAIN as CAMERA_DOMAIN
from homeassistant.components.vacuum import DOMAIN as VACUUM_DOMAIN
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.service import async_register_platform_entity_service
from homeassistant.helpers.typing import VolDictType

from .camera import DreameVacuumCameraEntity
from .const import (
    DOMAIN,
    CONSUMABLE_MAIN_BRUSH,
    CONSUMABLE_SIDE_BRUSH,
    CONSUMABLE_FILTER,
    CONSUMABLE_TANK_FILTER,
    CONSUMABLE_SENSOR,
    CONSUMABLE_MOP_PAD,
    CONSUMABLE_SILVER_ION,
    CONSUMABLE_DETERGENT,
    CONSUMABLE_SQUEEGEE,
    CONSUMABLE_ONBOARD_DIRTY_WATER_TANK,
    CONSUMABLE_DIRTY_WATER_CHANNEL,
    CONSUMABLE_DEODORIZER,
    CONSUMABLE_WHEEL,
    CONSUMABLE_SCALE_INHIBITOR,
    CONSUMABLE_FLUFFING_ROLLER,
    CONSUMABLE_ROLLER_MOP_FILTER,
    CONSUMABLE_WATER_OUTLET_FILTER,
    CONSUMABLE_WASHBOARD_CLEANING,
)
from .control.admin_services import ADMIN_SERVICES
from .vacuum import DreameVacuum


def by_room(value: Any) -> vol.Schema:
    """A value for each room, by its number."""
    return vol.Schema({vol.All(vol.Coerce(int), vol.Coerce(str)): value})


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Register the actions of the robot."""

    def register(name: str, schema: VolDictType, method: str, entity_domain: str = VACUUM_DOMAIN) -> None:
        async_register_platform_entity_service(
            hass,
            DOMAIN,
            name,
            admin_only=name in ADMIN_SERVICES,
            entity_domain=entity_domain,
            func=method,
            schema=schema,
        )

    register("update", {}, DreameVacuumCameraEntity.async_update.__name__, CAMERA_DOMAIN)

    register(
        "vacuum_request_map",
        {},
        DreameVacuum.async_request_map.__name__,
    )

    register(
        "vacuum_select_map",
        {
            vol.Required("map_id"): cv.positive_int,
        },
        DreameVacuum.async_select_map.__name__,
    )

    register(
        "vacuum_delete_map",
        {
            vol.Required("map_id"): cv.positive_int,
        },
        DreameVacuum.async_delete_map.__name__,
    )

    register(
        "vacuum_save_temporary_map",
        {},
        DreameVacuum.async_save_temporary_map.__name__,
    )

    register(
        "vacuum_discard_temporary_map",
        {},
        DreameVacuum.async_discard_temporary_map.__name__,
    )

    register(
        "vacuum_replace_temporary_map",
        {
            vol.Optional("map_id"): cv.positive_int,
        },
        DreameVacuum.async_replace_temporary_map.__name__,
    )

    register(
        "vacuum_clean_zone",
        {
            vol.Required("zone"): vol.Any(
                [
                    vol.ExactSequence(
                        [
                            vol.Coerce(int),
                            vol.Coerce(int),
                            vol.Coerce(int),
                            vol.Coerce(int),
                        ]
                    )
                ],
                vol.ExactSequence(
                    [
                        vol.Coerce(int),
                        vol.Coerce(int),
                        vol.Coerce(int),
                        vol.Coerce(int),
                    ]
                ),
            ),
            vol.Optional("repeats"): vol.Any(vol.Coerce(int), [vol.Coerce(int)]),
            vol.Optional("suction_level"): vol.Any(vol.Coerce(int), [vol.Coerce(int)]),
            vol.Optional("water_volume"): vol.Any(vol.Coerce(int), [vol.Coerce(int)]),
            vol.Optional("water_stain_cleaning"): cv.boolean,
        },
        DreameVacuum.async_clean_zone.__name__,
    )

    register(
        "vacuum_clean_segment",
        {
            vol.Required("segments"): vol.Any(vol.Coerce(int), [vol.Coerce(int)]),
            vol.Optional("repeats"): vol.Any(vol.Coerce(int), [vol.Coerce(int)]),
            vol.Optional("suction_level"): vol.Any(vol.Coerce(int), [vol.Coerce(int)]),
            vol.Optional("water_volume"): vol.Any(vol.Coerce(int), [vol.Coerce(int)]),
            vol.Optional("water_stain_cleaning"): cv.boolean,
        },
        DreameVacuum.async_clean_segment.__name__,
    )

    register(
        "vacuum_clean_spot",
        {
            vol.Required("points"): vol.Any(
                [
                    vol.ExactSequence(
                        [
                            vol.Coerce(int),
                            vol.Coerce(int),
                        ]
                    )
                ],
                vol.ExactSequence(
                    [
                        vol.Coerce(int),
                        vol.Coerce(int),
                    ]
                ),
            ),
            vol.Optional("repeats"): vol.Any(vol.Coerce(int), [vol.Coerce(int)]),
            vol.Optional("suction_level"): vol.Any(vol.Coerce(int), [vol.Coerce(int)]),
            vol.Optional("water_volume"): vol.Any(vol.Coerce(int), [vol.Coerce(int)]),
            vol.Optional("water_stain_cleaning"): cv.boolean,
        },
        DreameVacuum.async_clean_spot.__name__,
    )

    register(
        "vacuum_goto",
        {
            vol.Required("x"): vol.All(vol.Coerce(int)),
            vol.Required("y"): vol.All(vol.Coerce(int)),
        },
        DreameVacuum.async_goto.__name__,
    )

    register(
        "vacuum_follow_path",
        {
            vol.Optional("points"): vol.All(
                list,
                [
                    vol.ExactSequence(
                        [
                            vol.Coerce(int),
                            vol.Coerce(int),
                        ]
                    )
                ],
            ),
        },
        DreameVacuum.async_follow_path.__name__,
    )

    register(
        "vacuum_start_shortcut",
        {
            vol.Required("shortcut_id"): vol.All(vol.Coerce(int)),
        },
        DreameVacuum.async_start_shortcut.__name__,
    )

    register(
        "vacuum_set_restricted_zone",
        {
            vol.Optional("walls"): vol.All(
                list,
                [
                    vol.ExactSequence(
                        [
                            vol.Coerce(int),
                            vol.Coerce(int),
                            vol.Coerce(int),
                            vol.Coerce(int),
                        ]
                    )
                ],
            ),
            vol.Optional("zones"): vol.Any(
                vol.All(
                    list,
                    [
                        vol.ExactSequence(
                            [
                                vol.Coerce(int),
                                vol.Coerce(int),
                                vol.Coerce(int),
                                vol.Coerce(int),
                            ]
                        )
                    ],
                ),
                vol.All(
                    list,
                    [
                        vol.ExactSequence(
                            [
                                vol.Coerce(int),
                                vol.Coerce(int),
                                vol.Coerce(int),
                                vol.Coerce(int),
                                vol.Coerce(int),
                            ]
                        )
                    ],
                ),
            ),
            vol.Optional("no_mops"): vol.Any(
                vol.All(
                    list,
                    [
                        vol.ExactSequence(
                            [
                                vol.Coerce(int),
                                vol.Coerce(int),
                                vol.Coerce(int),
                                vol.Coerce(int),
                            ]
                        )
                    ],
                ),
                vol.All(
                    list,
                    [
                        vol.ExactSequence(
                            [
                                vol.Coerce(int),
                                vol.Coerce(int),
                                vol.Coerce(int),
                                vol.Coerce(int),
                                vol.Coerce(int),
                            ]
                        )
                    ],
                ),
            ),
        },
        DreameVacuum.async_set_restricted_zone.__name__,
    )

    register(
        "vacuum_set_carpet_area",
        {
            vol.Optional("carpets"): vol.Any(
                vol.All(
                    list,
                    [
                        vol.ExactSequence(
                            [
                                vol.Coerce(int),
                                vol.Coerce(int),
                                vol.Coerce(int),
                                vol.Coerce(int),
                            ]
                        )
                    ],
                ),
                vol.All(
                    list,
                    [
                        vol.ExactSequence(
                            [
                                vol.Coerce(int),
                                vol.Coerce(int),
                                vol.Coerce(int),
                                vol.Coerce(int),
                                vol.Any(vol.Coerce(int), None),
                            ]
                        )
                    ],
                ),
                vol.All(
                    list,
                    [
                        vol.ExactSequence(
                            [
                                vol.Coerce(int),
                                vol.Coerce(int),
                                vol.Coerce(int),
                                vol.Coerce(int),
                                vol.Any(vol.Coerce(int), None),
                                vol.Any(vol.Coerce(int), None),
                            ]
                        )
                    ],
                ),
                vol.All(
                    list,
                    [
                        vol.ExactSequence(
                            [
                                vol.Coerce(int),
                                vol.Coerce(int),
                                vol.Coerce(int),
                                vol.Coerce(int),
                                vol.Any(vol.Coerce(int), None),
                                vol.Any(vol.Coerce(int), None),
                                vol.Any(vol.Coerce(int), None),
                            ]
                        )
                    ],
                ),
            ),
            vol.Optional("deleted_carpets"): vol.Any(
                vol.All(
                    list,
                    [
                        vol.ExactSequence(
                            [
                                vol.Coerce(int),
                                vol.Coerce(int),
                                vol.Coerce(int),
                                vol.Coerce(int),
                            ]
                        )
                    ],
                ),
                vol.All(
                    list,
                    [
                        vol.ExactSequence(
                            [
                                vol.Coerce(int),
                                vol.Coerce(int),
                                vol.Coerce(int),
                                vol.Coerce(int),
                                vol.Coerce(int),
                            ]
                        )
                    ],
                ),
            ),
        },
        DreameVacuum.async_set_carpet_area.__name__,
    )

    register(
        "vacuum_set_carpet_type",
        {
            vol.Required("id"): vol.Any(vol.Coerce(int), [vol.Coerce(int)]),
            vol.Required("object_type"): vol.Any(vol.Coerce(int), [vol.Coerce(int)]),
            vol.Optional("carpet_type"): vol.Any(vol.Coerce(int), [vol.Coerce(int)]),
        },
        DreameVacuum.async_set_carpet_type.__name__,
    )

    register(
        "vacuum_set_virtual_threshold",
        {
            vol.Optional("virtual_thresholds"): vol.All(
                list,
                [
                    vol.ExactSequence(
                        [
                            vol.Coerce(int),
                            vol.Coerce(int),
                            vol.Coerce(int),
                            vol.Coerce(int),
                        ]
                    )
                ],
            ),
        },
        DreameVacuum.async_set_virtual_threshold.__name__,
    )

    register(
        "vacuum_set_threshold",
        {
            vol.Optional("passable_thresholds"): vol.All(
                list,
                [
                    vol.ExactSequence(
                        [
                            vol.Coerce(int),
                            vol.Coerce(int),
                            vol.Coerce(int),
                            vol.Coerce(int),
                        ]
                    )
                ],
            ),
            vol.Optional("impassable_thresholds"): vol.All(
                list,
                [
                    vol.ExactSequence(
                        [
                            vol.Coerce(int),
                            vol.Coerce(int),
                            vol.Coerce(int),
                            vol.Coerce(int),
                        ]
                    )
                ],
            ),
            vol.Optional("ramps"): vol.All(
                list,
                [
                    vol.ExactSequence(
                        [
                            vol.Coerce(int),
                            vol.Coerce(int),
                            vol.Coerce(int),
                            vol.Coerce(int),
                            vol.Coerce(int),
                        ]
                    )
                ],
            ),
        },
        DreameVacuum.async_set_threshold.__name__,
    )

    register(
        "vacuum_set_predefined_points",
        {
            vol.Optional("points"): vol.All(
                list,
                [
                    vol.ExactSequence(
                        [
                            vol.Coerce(int),
                            vol.Coerce(int),
                        ]
                    )
                ],
            ),
        },
        DreameVacuum.async_set_predefined_points.__name__,
    )

    register(
        "vacuum_remote_control_move_step",
        {
            vol.Required("velocity"): vol.All(vol.Coerce(int), vol.Clamp(min=-600, max=600)),
            vol.Required("rotation"): vol.All(vol.Coerce(int), vol.Clamp(min=-360, max=360)),
            vol.Optional("prompt"): cv.boolean,
        },
        DreameVacuum.async_remote_control_move_step.__name__,
    )

    register(
        "vacuum_install_voice_pack",
        {
            vol.Required("lang_id"): cv.string,
            vol.Required("url"): cv.url,
            vol.Required("md5"): cv.string,
            vol.Required("size"): cv.positive_int,
        },
        DreameVacuum.async_install_voice_pack.__name__,
    )

    register(
        "vacuum_rename_map",
        {
            vol.Required("map_id"): cv.positive_int,
            vol.Required("map_name"): cv.string,
        },
        DreameVacuum.async_rename_map.__name__,
    )

    register(
        "vacuum_restore_map",
        {
            vol.Required("recovery_map_index"): cv.positive_int,
            vol.Optional("map_id"): cv.positive_int,
        },
        DreameVacuum.async_restore_map.__name__,
    )

    register(
        "vacuum_restore_map_from_file",
        {
            vol.Required("file_url"): cv.url,
            vol.Optional("map_id"): cv.positive_int,
        },
        DreameVacuum.async_restore_map_from_file.__name__,
    )

    register(
        "vacuum_backup_map",
        {
            vol.Optional("map_id"): cv.positive_int,
        },
        DreameVacuum.async_backup_map.__name__,
    )

    register(
        "vacuum_merge_segments",
        {
            vol.Optional("map_id"): cv.positive_int,
            vol.Required("segments"): vol.All([vol.Coerce(int)]),
        },
        DreameVacuum.async_merge_segments.__name__,
    )

    register(
        "vacuum_split_segments",
        {
            vol.Optional("map_id"): cv.positive_int,
            vol.Required("segment"): vol.All(vol.Coerce(int)),
            vol.Required("line"): vol.All(
                list,
                vol.ExactSequence(
                    [
                        vol.Coerce(int),
                        vol.Coerce(int),
                        vol.Coerce(int),
                        vol.Coerce(int),
                    ]
                ),
            ),
        },
        DreameVacuum.async_split_segments.__name__,
    )

    register(
        "vacuum_rename_segment",
        {
            vol.Required("segment_id"): cv.positive_int,
            vol.Required("segment_name"): cv.string,
        },
        DreameVacuum.async_rename_segment.__name__,
    )

    register(
        "vacuum_set_cleaning_sequence",
        {
            vol.Required("cleaning_sequence"): cv.ensure_list,
        },
        DreameVacuum.async_set_cleaning_sequence.__name__,
    )

    register(
        "vacuum_set_custom_cleaning",
        {
            vol.Required("segment_id"): cv.ensure_list,
            vol.Required("suction_level"): cv.ensure_list,
            vol.Required("repeats"): cv.ensure_list,
            vol.Optional("water_volume"): cv.ensure_list,
            vol.Optional("cleaning_mode"): cv.ensure_list,
            vol.Optional("custom_mopping_route"): cv.ensure_list,
            vol.Optional("cleaning_route"): cv.ensure_list,
            vol.Optional("wetness_level"): cv.ensure_list,
            vol.Optional("mop_temperature"): cv.ensure_list,
            vol.Optional("mop_pressure"): cv.ensure_list,
        },
        DreameVacuum.async_set_custom_cleaning.__name__,
    )

    register(
        "vacuum_set_custom_carpet_cleaning",
        {
            vol.Required("id"): vol.Any(vol.Coerce(int), [vol.Coerce(int)]),
            vol.Required("object_type"): vol.Any(vol.Coerce(int), [vol.Coerce(int)]),
            vol.Optional("carpet_cleaning"): vol.Any(vol.Coerce(int), [vol.Coerce(int)]),
            vol.Optional("carpet_preferences"): vol.Any(
                [vol.Coerce(str)], [[vol.Coerce(str)]], [vol.Coerce(int)], [[vol.Coerce(int)]]
            ),
        },
        DreameVacuum.async_set_custom_carpet_cleaning.__name__,
    )

    register(
        "vacuum_set_segment_type",
        {
            vol.Required("type"): by_room(vol.ExactSequence([vol.Coerce(int), vol.Coerce(int), vol.Any(None, vol.Coerce(str))])),
            vol.Optional("map_id"): vol.Coerce(int),
        },
        DreameVacuum.async_set_segment_type.__name__,
    )

    register(
        "vacuum_set_hidden_segments",
        {
            vol.Optional("segments"): vol.All(list, [vol.Coerce(int)]),
            vol.Optional("map_id"): vol.Coerce(int),
        },
        DreameVacuum.async_set_hidden_segments.__name__,
    )

    register(
        "vacuum_set_floor_material",
        {
            vol.Required("material"): by_room(vol.ExactSequence([vol.Coerce(int), vol.Any(None, vol.Coerce(int))])),
            vol.Optional("map_id"): vol.Coerce(int),
        },
        DreameVacuum.async_set_floor_material.__name__,
    )

    register(
        "vacuum_set_furniture",
        {
            vol.Optional("furnitures"): vol.All(
                list,
                [
                    vol.ExactSequence(
                        [
                            vol.Coerce(int),
                            vol.Coerce(int),
                            vol.Coerce(int),
                            vol.Coerce(int),
                            vol.Coerce(int),
                            vol.Coerce(int),
                            vol.Coerce(int),
                            vol.Coerce(int),
                            vol.Coerce(float),
                            vol.Coerce(int),
                            vol.Coerce(int),
                        ]
                    )
                ],
            ),
        },
        DreameVacuum.async_set_furniture.__name__,
    )

    register(
        "vacuum_set_curtain",
        {
            vol.Optional("curtains"): vol.All(
                list,
                [
                    vol.ExactSequence(
                        [
                            vol.Coerce(int),
                            vol.Coerce(int),
                            vol.Coerce(int),
                            vol.Coerce(int),
                        ]
                    )
                ],
            ),
        },
        DreameVacuum.async_set_curtain.__name__,
    )

    register(
        "vacuum_set_mop_type",
        {
            vol.Required("mop_type"): by_room(vol.All(vol.Coerce(str), vol.Upper, vol.In(["A", "B", "C"]))),
            vol.Optional("map_id"): vol.Coerce(int),
        },
        DreameVacuum.async_set_mop_type.__name__,
    )

    register(
        "vacuum_reset_consumable",
        {
            vol.Required("consumable"): vol.In(
                [
                    CONSUMABLE_MAIN_BRUSH,
                    CONSUMABLE_SIDE_BRUSH,
                    CONSUMABLE_FILTER,
                    CONSUMABLE_TANK_FILTER,
                    CONSUMABLE_SENSOR,
                    CONSUMABLE_MOP_PAD,
                    CONSUMABLE_SILVER_ION,
                    CONSUMABLE_DETERGENT,
                    CONSUMABLE_SQUEEGEE,
                    CONSUMABLE_ONBOARD_DIRTY_WATER_TANK,
                    CONSUMABLE_DIRTY_WATER_CHANNEL,
                    CONSUMABLE_DEODORIZER,
                    CONSUMABLE_WHEEL,
                    CONSUMABLE_SCALE_INHIBITOR,
                    CONSUMABLE_FLUFFING_ROLLER,
                    CONSUMABLE_ROLLER_MOP_FILTER,
                    CONSUMABLE_WATER_OUTLET_FILTER,
                    CONSUMABLE_WASHBOARD_CLEANING,
                ]
            ),
        },
        DreameVacuum.async_reset_consumable.__name__,
    )

    register(
        "vacuum_rename_shortcut",
        {
            vol.Required("shortcut_id"): cv.positive_int,
            vol.Required("shortcut_name"): cv.string,
        },
        DreameVacuum.async_rename_shortcut.__name__,
    )

    register(
        "vacuum_delete_shortcut",
        {vol.Required("shortcut_id"): cv.positive_int},
        DreameVacuum.async_delete_shortcut.__name__,
    )

    register(
        "vacuum_set_obstacle_ignore",
        {
            vol.Required("x"): vol.All(vol.Coerce(float)),
            vol.Required("y"): vol.All(vol.Coerce(float)),
            vol.Required("obstacle_ignored"): vol.All(vol.Coerce(bool)),
        },
        DreameVacuum.async_set_obstacle_ignore.__name__,
    )

    register(
        "vacuum_set_router_position",
        {
            vol.Required("x"): vol.All(vol.Coerce(int)),
            vol.Required("y"): vol.All(vol.Coerce(int)),
        },
        DreameVacuum.async_set_router_position.__name__,
    )

    register(
        "vacuum_set_walls",
        {
            vol.Optional("walls"): by_room([vol.ExactSequence([vol.Any(int, float)] * 8 + [vol.Any(None, int, float)] * 3)]),
            vol.Optional("doors"): vol.All(
                list,
                [
                    vol.ExactSequence(
                        [
                            vol.Coerce(int),
                            vol.Coerce(int),
                            vol.Coerce(int),
                            vol.Coerce(int),
                            vol.Coerce(int),
                            vol.Coerce(int),
                            vol.Coerce(int),
                            vol.Coerce(int),
                            vol.Coerce(int),
                            vol.Coerce(int),
                            vol.Coerce(int),
                        ]
                    )
                ],
            ),
            vol.Optional("map_id"): vol.Coerce(int),
        },
        DreameVacuum.async_set_walls.__name__,
    )

    register(
        "vacuum_set_property",
        {
            vol.Required("key"): cv.string,
            vol.Optional("value"): vol.Any(vol.Coerce(int), vol.Coerce(str), vol.Coerce(bool)),
            vol.Optional("params"): vol.Any([vol.Coerce(int)], [vol.Coerce(str)], [vol.Coerce(bool)]),
        },
        DreameVacuum.async_set_property.__name__,
    )

    register(
        "vacuum_call_action",
        {vol.Required("key"): cv.string, vol.Optional("value"): cv.string},
        DreameVacuum.async_call_action.__name__,
    )
