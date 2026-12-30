
from pyspark.sql import DataFrame
from pyspark.sql import functions as F
from pyspark.sql.types import (
    DateType,
    TimestampType,
    IntegerType,
    LongType,
    DoubleType,
    DecimalType,
    StringType,
)
from spark.utils.schema_loader import load_flight_schema


def apply_schema(raw_df: DataFrame, schema):
    """Convert raw string columns to contract-defined types."""

    missing = set(schema.fieldNames()) - set(raw_df.columns)

    if missing:
        raise ValueError(
            f"Missing required input columns: {sorted(missing)}"
        )

    converted_columns = []
    error_columns = []

    for field in schema.fields:
        name = field.name
        dtype = field.dataType

        raw = F.col(name)
        cleaned = F.trim(raw)

        if isinstance(dtype, TimestampType):
            converted = F.to_timestamp(cleaned)
        elif isinstance(dtype, DateType):
            converted = F.to_date(cleaned, "yyyy-MM-dd")
        elif isinstance(
            dtype,
            (IntegerType, LongType, DoubleType, DecimalType),
        ):
            converted = cleaned.cast(dtype)
        elif isinstance(dtype, StringType):
            converted = raw
        else:
            raise ValueError(
                f"Unsupported conversion for {name}: {dtype}"
            )

        converted_columns.append(converted.alias(name))

        conversion_failed = (
            raw.isNotNull()
            & (cleaned != "")
            & converted.isNull()
        )

        error_columns.append(
            F.when(
                conversion_failed,
                F.lit(f"INVALID_TYPE:{name}"),
            )
        )

    extra_columns = []

    if "_raw_record" in raw_df.columns:
        extra_columns.append(F.col("_raw_record"))

    result = raw_df.select(
        *converted_columns,
        *extra_columns,
        F.array(*error_columns).alias("_errors_raw"),
    )

    return (
        result
        .withColumn(
            "_type_errors",
            F.filter(
                F.col("_errors_raw"),
                lambda x: x.isNotNull(),
            ),
        )
        .drop("_errors_raw")
    )
