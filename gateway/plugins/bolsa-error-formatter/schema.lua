local typedefs = require "kong.db.schema.typedefs"

return {
  name = "bolsa-error-formatter",
  fields = {
    { consumer = typedefs.no_consumer },
    { protocols = typedefs.protocols_http },
    {
      config = {
        type = "record",
        fields = {
          { retry_after_seconds = { type = "integer", default = 30, gt = 0 } },
        },
      },
    },
  },
}
