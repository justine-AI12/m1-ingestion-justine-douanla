from ingest.db import get_connection


def main():
    with get_connection() as conn:
        print("Connexion à Oracle réussie !")


if __name__ == "__main__":
    main()