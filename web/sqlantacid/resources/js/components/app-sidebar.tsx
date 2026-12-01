import { Link, usePage } from '@inertiajs/react';
import { EditIcon, HelpCircle, Settings } from 'lucide-react';
import AppLogo from '@/components/app-logo';
import { NavFooter } from '@/components/nav-footer';
import { NavMain } from '@/components/nav-main';
import { NavUser } from '@/components/nav-user';
import {
    Sidebar,
    SidebarContent,
    SidebarFooter,
    SidebarHeader,
    SidebarMenu,
    SidebarMenuButton,
    SidebarMenuItem,
    SidebarTrigger,
} from '@/components/ui/sidebar';
import type { NavItem, User } from '@/types';

const mainNavItems: NavItem[] = [
    {
        title: 'New chat',
        href: '/chat',
        icon: EditIcon,
    },
];

const footerNavItems: NavItem[] = [
    {
        title: 'Settings',
        href: '/',
        icon: Settings,
    },
    {
        title: 'Help',
        href: '/',
        icon: HelpCircle,
    },
];

type PageProps = {
    auth: {
        user: User | null;
    };
};

export function AppSidebar() {
    const { auth } = usePage<PageProps>().props;

    return (
        <Sidebar collapsible="icon" variant="inset">
            <SidebarHeader>
                <SidebarMenu>
                    <SidebarMenuItem>
                        <div className="relative flex items-center gap-2 group-data-[collapsible=icon]:justify-center">
                            <SidebarMenuButton
                                size="lg"
                                asChild
                                className="group-data-[collapsible=icon]:pointer-events-none"
                            >
                                <Link href="/" prefetch aria-label="Home">
                                    <AppLogo />
                                </Link>
                            </SidebarMenuButton>
                            <SidebarTrigger className="h-8 w-8 shrink-0 group-data-[collapsible=icon]:absolute group-data-[collapsible=icon]:inset-0 group-data-[collapsible=icon]:z-20 group-data-[collapsible=icon]:h-full group-data-[collapsible=icon]:w-full" />
                        </div>
                    </SidebarMenuItem>
                </SidebarMenu>
            </SidebarHeader>

            <SidebarContent>
                <NavMain items={mainNavItems} />
            </SidebarContent>

            {!auth.user ? (
                <SidebarFooter>
                    <NavFooter items={footerNavItems} className="mt-auto" />
                    <NavUser />
                </SidebarFooter>
            ) : (
                <SidebarFooter>
                    <NavUser />
                </SidebarFooter>
            )}
        </Sidebar>
    );
}
