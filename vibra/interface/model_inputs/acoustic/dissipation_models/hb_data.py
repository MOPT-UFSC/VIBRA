from dataclasses import dataclass, fields


@dataclass
class HametBerengierData:
    porosity: float
    tortuosity: float
    flow_resistivity: float
    model: str = "Hamet-Berengier"

    def get_data(self) -> dict:
        data = {}
        for attr, value in self.__dict__.items():
            data[attr] = value

        return data

    def get_parameters_position(self) -> dict:
        parameters = {}

        for index, field in enumerate(fields(HametBerengierData)):
            parameters[index] = field.name

        return parameters

    def __str__(self) -> str:
        string = ""
        for attr, value in self.__dict__.items():
            string += attr + ": " + str(value) + " "

        return string

    @classmethod
    def set_data(cls, data: dict) -> "HametBerengierData":
        if "values" in data:
            data.pop("values")

        return HametBerengierData(**data)
