from flask_restx import Namespace, Resource, fields

from app.services.hello_service import HelloService

hello_service = HelloService()

hello_ns = Namespace("hello", description="Initial Hello World endpoint")

hello_response_model = hello_ns.model(
    "HelloResponse",
    {
        "message": fields.String(
            required=True,
            description="Greeting message",
            example="Hello World Patient Management System Frontend",
        ),
    },
)


@hello_ns.route("")
class HelloResource(Resource):
    @hello_ns.doc("get_hello")
    @hello_ns.marshal_with(hello_response_model, code=200)
    def get(self) -> tuple[dict[str, str], int]:
        """Return the Hello World greeting message."""
        return {"message": hello_service.get_greeting()}, 200


hello_one_ns = Namespace("hello-one", description="Hello Anish endpoint")

hello_one_response_model = hello_one_ns.model(
    "HelloOneResponse",
    {
        "message": fields.String(
            required=True,
            description="Greeting message for Anish",
            example="Hello Anish",
        ),
    },
)


@hello_one_ns.route("")
class HelloOneResource(Resource):
    @hello_one_ns.doc("get_hello_one")
    @hello_one_ns.marshal_with(hello_one_response_model, code=200)
    def get(self) -> tuple[dict[str, str], int]:
        """Return the Hello Anish greeting message."""
        return {"message": hello_service.get_anish_greeting()}, 200


hello_two_ns = Namespace("hello-two", description="Anish Miya string endpoint")


@hello_two_ns.route("")
class HelloTwoResource(Resource):
    @hello_two_ns.doc("get_hello_two")
    def get(self) -> tuple[str, int]:
        """Return just 'Anish Miya'."""
        return hello_service.get_anish_miya_greeting(), 200
