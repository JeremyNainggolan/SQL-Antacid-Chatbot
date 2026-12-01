export default function AppLogo() {
    return (
        <>
            <div className="flex aspect-square size-8 items-center justify-center overflow-hidden rounded-md text-sidebar-primary-foreground">
                <img
                    src="/logo/logo.png"
                    alt="SQL Antacid"
                    className="size-full object-cover"
                />
            </div>
        </>
    );
}
