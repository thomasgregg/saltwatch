import esphome.codegen as cg
from esphome.components import text, text_sensor
import esphome.config_validation as cv
from esphome.const import CONF_ID, ENTITY_CATEGORY_CONFIG, ENTITY_CATEGORY_DIAGNOSTIC
import esphome.final_validate as fv

AUTO_LOAD = ["text", "text_sensor"]
DEPENDENCIES = ["esp32", "wifi", "mdns", "ota"]

CONF_ADDRESS = "address"
CONF_STATUS = "status"

ns = cg.esphome_ns.namespace("saltwatch_hostname")
LocalHostname = ns.class_("LocalHostname", cg.Component)
HostnameText = ns.class_("HostnameText", text.Text)

CONFIG_SCHEMA = cv.Schema(
    {
        cv.GenerateID(): cv.declare_id(LocalHostname),
        cv.Required(CONF_ADDRESS): text.text_schema(
            HostnameText, entity_category=ENTITY_CATEGORY_CONFIG, mode="TEXT"
        ),
        cv.Required(CONF_STATUS): text_sensor.text_sensor_schema(
            entity_category=ENTITY_CATEGORY_DIAGNOSTIC
        ),
    }
).extend(cv.COMPONENT_SCHEMA)


def _validate(config):
    if fv.full_config.get()["mdns"].get("disabled"):
        raise cv.Invalid("SaltWatch's local web address requires mDNS to be enabled")
    return config


FINAL_VALIDATE_SCHEMA = _validate


async def to_code(config):
    var = cg.new_Pvariable(config[CONF_ID])
    await cg.register_component(var, config)
    address_config = config[CONF_ADDRESS]
    address = cg.new_Pvariable(address_config[CONF_ID], var)
    await text.register_text(address, address_config, max_length=64)
    status = await text_sensor.new_text_sensor(config[CONF_STATUS])
    cg.add(var.set_entities(address, status))
