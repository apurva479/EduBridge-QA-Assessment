from pydantic import BaseModel, TypeAdapter


class Record(BaseModel):
    id: int


class Course(Record):
    fullname: str
    shortname: str
    categoryid: int
    summary: str
    enablecompletion: int | None = None


class Courses(BaseModel):
    courses: list[Course]


class Warning(BaseModel):
    warningcode: str
    message: str


class CourseDeletion(BaseModel):
    warnings: list[Warning]


class User(Record):
    username: str


class Function(BaseModel):
    name: str


class SiteInfo(BaseModel):
    username: str
    release: str = ""
    functions: list[Function]


class Role(BaseModel):
    roleid: int


class Enrolled(Record):
    roles: list[Role]


class Module(Record):
    name: str
    modname: str


class Section(Record):
    name: str
    modules: list[Module]


class AssignCourse(Record):
    assignments: list[Record]


class Assignments(BaseModel):
    courses: list[AssignCourse]


COURSES = TypeAdapter(Courses)
RECORDS = TypeAdapter(list[Record])
USERS = TypeAdapter(list[User])
SITE = TypeAdapter(SiteInfo)
ENROLLED = TypeAdapter(list[Enrolled])
CONTENTS = TypeAdapter(list[Section])
ASSIGNMENTS = TypeAdapter(Assignments)
VOID = TypeAdapter(type(None))
COURSE_DELETION: TypeAdapter[CourseDeletion | None] = TypeAdapter(CourseDeletion | None)
